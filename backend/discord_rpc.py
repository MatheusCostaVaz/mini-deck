"""Cliente Discord Local RPC/IPC assíncrono para Windows (Mini Deck IoT).

Comunica-se diretamente com o Discord Desktop via Named Pipe nativo
(`\\\\.\\pipe\\discord-ipc-0..9`) usando apenas a biblioteca padrão Python + ctypes
(zero dependências externas, compatível com o runtime portátil do MiniDeckSetup.exe):

- Detecta em tempo real (push sem latência) quando o usuário entra ou sai de um
  canal de voz (`VOICE_CHANNEL_SELECT` + `GET_SELECTED_VOICE_CHANNEL`).
- Mantém o estado de mute do microfone no Discord 100% sincronizado mesmo quando
  alternado direto no aplicativo (`VOICE_SETTINGS_UPDATE` + `GET_VOICE_SETTINGS`).
- Alterna o mute exclusivo do Discord via `SET_VOICE_SETTINGS` (`{"mute": ...}`),
  sem alterar o microfone global do Windows e sem depender de atalhos de teclado.
- Persiste e renova automaticamente o token OAuth2 em `discord_rpc_token.json`
  (ignorado pelo Git), exigindo apenas uma autorização única dentro do Discord.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import logging
import os
from pathlib import Path
import struct
import sys
import time
from typing import Awaitable, Callable, Optional
import urllib.error
import urllib.parse
import urllib.request
import uuid

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    _GENERIC_READ = 0x80000000
    _GENERIC_WRITE = 0x40000000
    _OPEN_EXISTING = 3
    _INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
    _ERROR_FILE_NOT_FOUND = 2
    _ERROR_PIPE_BUSY = 231

    _kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    _kernel32.CreateFileW.restype = wintypes.HANDLE

    _kernel32.PeekNamedPipe.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.DWORD),
    ]
    _kernel32.PeekNamedPipe.restype = wintypes.BOOL

    _kernel32.ReadFile.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.c_void_p,
    ]
    _kernel32.ReadFile.restype = wintypes.BOOL

    _kernel32.WriteFile.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.c_void_p,
    ]
    _kernel32.WriteFile.restype = wintypes.BOOL

    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL
else:
    _kernel32 = None
    _INVALID_HANDLE_VALUE = -1

OP_HANDSHAKE = 0
OP_FRAME = 1
OP_CLOSE = 2
OP_PING = 3
OP_PONG = 4

DISCORD_TOKEN_URL = "https://discord.com/api/oauth2/token"
DEFAULT_REDIRECT_URI = "http://127.0.0.1"
USER_AGENT = "MiniDeckIoT/2.5 (+https://github.com/MatheusCostaVaz/mini-deck)"

PRIMARY_SCOPES = ["rpc", "rpc.voice.read", "rpc.voice.write"]
FALLBACK_SCOPES = ["rpc"]


@dataclass
class DiscordVoiceState:
    in_voice: bool = False
    muted: bool = False
    connected: bool = False


class _WindowsNamedPipe:
    """Wrapper leve e não-bloqueante para `\\\\.\\pipe\\discord-ipc-N`."""

    def __init__(self, handle: int, path: str) -> None:
        self.handle: Optional[int] = handle
        self.path = path

    @classmethod
    def connect_discord(cls) -> Optional["_WindowsNamedPipe"]:
        if _kernel32 is None:
            return None
        for idx in range(10):
            pipe_path = rf"\\.\pipe\discord-ipc-{idx}"
            handle = _kernel32.CreateFileW(
                pipe_path,
                _GENERIC_READ | _GENERIC_WRITE,
                0,
                None,
                _OPEN_EXISTING,
                0,
                None,
            )
            if handle != _INVALID_HANDLE_VALUE and handle != 0:
                return cls(handle, pipe_path)
        return None

    def close(self) -> None:
        if self.handle is not None and _kernel32 is not None:
            try:
                _kernel32.CloseHandle(self.handle)
            except OSError:
                pass
            self.handle = None

    def available_bytes(self) -> int:
        if self.handle is None or _kernel32 is None:
            raise ConnectionError("Discord IPC pipe fechada")
        avail = wintypes.DWORD(0)
        ok = _kernel32.PeekNamedPipe(
            self.handle, None, 0, None, ctypes.byref(avail), None
        )
        if not ok:
            err = ctypes.get_last_error()
            raise ConnectionError(f"Discord IPC desconectado (Win32 err={err})")
        return int(avail.value)

    def _read_exact(self, nbytes: int, timeout_s: float = 2.0) -> bytes:
        if self.handle is None or _kernel32 is None:
            raise ConnectionError("Discord IPC pipe fechada")
        chunks = bytearray()
        deadline = time.monotonic() + timeout_s
        while len(chunks) < nbytes:
            remaining = nbytes - len(chunks)
            avail = self.available_bytes()
            if avail <= 0:
                if time.monotonic() >= deadline:
                    raise TimeoutError("Timeout lendo frame do Discord IPC")
                time.sleep(0.005)
                continue
            to_read = min(remaining, avail)
            buf = ctypes.create_string_buffer(to_read)
            read_cnt = wintypes.DWORD(0)
            ok = _kernel32.ReadFile(
                self.handle, buf, to_read, ctypes.byref(read_cnt), None
            )
            if not ok or read_cnt.value == 0:
                err = ctypes.get_last_error()
                raise ConnectionError(f"Falha na leitura do Discord IPC (Win32 err={err})")
            chunks.extend(buf.raw[: read_cnt.value])
        return bytes(chunks)

    def read_frame_nowait(self) -> Optional[tuple[int, dict]]:
        if self.available_bytes() < 8:
            return None
        header = self._read_exact(8)
        op, length = struct.unpack("<II", header)
        if length > 2_000_000:
            raise ConnectionError(f"Frame Discord IPC inválido (length={length})")
        body = self._read_exact(length) if length > 0 else b"{}"
        try:
            payload = json.loads(body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            payload = {}
        return op, payload

    def write_frame(self, op: int, payload: dict) -> None:
        if self.handle is None or _kernel32 is None:
            raise ConnectionError("Discord IPC pipe fechada")
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        packet = struct.pack("<II", op, len(raw)) + raw
        total = len(packet)
        offset = 0
        while offset < total:
            view = packet[offset:]
            written = wintypes.DWORD(0)
            ok = _kernel32.WriteFile(
                self.handle, view, len(view), ctypes.byref(written), None
            )
            if not ok or written.value == 0:
                err = ctypes.get_last_error()
                raise ConnectionError(f"Falha na escrita do Discord IPC (Win32 err={err})")
            offset += int(written.value)


class DiscordVoiceRPC:
    """Gerencia conexão local RPC com o Discord para monitorar voz e alternar mute."""

    def __init__(
        self,
        base_dir: Path,
        logger: logging.Logger,
        on_state_change: Optional[Callable[[bool, bool], Awaitable[None]]] = None,
    ) -> None:
        self._base_dir = base_dir
        self.log = logger
        self._on_state_change = on_state_change

        self._creds_path = self._base_dir / "discord_rpc.json"
        self._token_path = self._base_dir / "discord_rpc_token.json"
        self._config_path = self._base_dir / "config.json"

        self._client_id: str = ""
        self._client_secret: str = ""
        self._redirect_uri: str = DEFAULT_REDIRECT_URI
        self._creds_mtime: float = -1.0
        self._missing_creds_logged: bool = False

        self._pipe: Optional[_WindowsNamedPipe] = None
        self._pending: dict[str, asyncio.Future[dict]] = {}
        self._state = DiscordVoiceState()
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()
        self._auth_denied_until: float = 0.0

    @property
    def in_voice(self) -> bool:
        return self._state.in_voice

    @property
    def muted(self) -> bool:
        return self._state.muted

    @property
    def is_connected(self) -> bool:
        return self._state.connected

    @property
    def is_configured(self) -> bool:
        self._load_credentials()
        return bool(self._client_id and self._client_secret)

    # ------------------------------------------------------------------
    # Carregamento de Credenciais (hot-reload) e Cache de Token OAuth2
    # ------------------------------------------------------------------

    def _load_credentials(self) -> tuple[str, str, str]:
        env_id = os.environ.get("MINIDECK_DISCORD_CLIENT_ID", "").strip()
        env_secret = os.environ.get("MINIDECK_DISCORD_CLIENT_SECRET", "").strip()
        env_redir = os.environ.get("MINIDECK_DISCORD_REDIRECT_URI", "").strip()
        if env_id and env_secret:
            self._client_id = env_id
            self._client_secret = env_secret
            self._redirect_uri = env_redir or DEFAULT_REDIRECT_URI
            return self._client_id, self._client_secret, self._redirect_uri

        # Verifica mtime de discord_rpc.json e config.json para hot-reload sem reiniciar
        latest_mtime = -1.0
        for p in (self._creds_path, self._config_path):
            try:
                if p.exists():
                    latest_mtime = max(latest_mtime, p.stat().st_mtime)
            except OSError:
                pass

        if latest_mtime == self._creds_mtime and self._creds_mtime >= 0.0:
            return self._client_id, self._client_secret, self._redirect_uri
        self._creds_mtime = latest_mtime

        cid = ""
        csec = ""
        redir = DEFAULT_REDIRECT_URI

        # 1. Preferência: backend/discord_rpc.json (ignorado pelo Git)
        if self._creds_path.exists():
            try:
                data = json.loads(self._creds_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    cid = str(data.get("client_id", "")).strip()
                    csec = str(data.get("client_secret", "")).strip()
                    redir = str(data.get("redirect_uri", DEFAULT_REDIRECT_URI)).strip() or DEFAULT_REDIRECT_URI
            except (OSError, json.JSONDecodeError) as exc:
                self.log.warning("[Discord RPC] Erro lendo %s: %s", self._creds_path.name, exc)

        # 2. Alternativa: bloco opcional "discord_rpc" em backend/config.json
        if (not cid or not csec) and self._config_path.exists():
            try:
                cfg = json.loads(self._config_path.read_text(encoding="utf-8"))
                section = cfg.get("discord_rpc") if isinstance(cfg, dict) else None
                if isinstance(section, dict):
                    cid = cid or str(section.get("client_id", "")).strip()
                    csec = csec or str(section.get("client_secret", "")).strip()
                    redir = str(section.get("redirect_uri", redir)).strip() or DEFAULT_REDIRECT_URI
            except (OSError, json.JSONDecodeError):
                pass

        self._client_id = cid
        self._client_secret = csec
        self._redirect_uri = redir
        if cid and csec:
            self._missing_creds_logged = False
        return self._client_id, self._client_secret, self._redirect_uri

    def _load_cached_token(self, client_id: str) -> Optional[dict]:
        if not self._token_path.exists():
            return None
        try:
            data = json.loads(self._token_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("client_id") == client_id and data.get("access_token"):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return None

    def _save_cached_token(self, client_id: str, token_resp: dict) -> dict:
        expires_in = int(token_resp.get("expires_in", 604800))
        payload = {
            "client_id": client_id,
            "access_token": str(token_resp.get("access_token", "")),
            "refresh_token": str(token_resp.get("refresh_token", "")),
            "expires_at": time.time() + max(60, expires_in - 300),
            "scope": str(token_resp.get("scope", "")),
        }
        try:
            self._token_path.write_text(
                json.dumps(payload, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            self.log.warning("[Discord RPC] Não foi possível salvar cache do token: %s", exc)
        return payload

    def _clear_cached_token(self) -> None:
        try:
            if self._token_path.exists():
                self._token_path.unlink()
        except OSError:
            pass

    @staticmethod
    def _post_oauth_token_sync(form_data: dict[str, str]) -> tuple[int, dict]:
        body = urllib.parse.urlencode(form_data).encode("utf-8")
        req = urllib.request.Request(
            DISCORD_TOKEN_URL,
            data=body,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return resp.status, json.loads(raw)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {"raw": raw}
            return exc.code, parsed
        except Exception as exc:
            return 0, {"error": str(exc)}

    async def _exchange_code_for_token(
        self,
        client_id: str,
        client_secret: str,
        code: str,
        redirect_uri: str,
    ) -> Optional[dict]:
        # Tenta primeiro COM redirect_uri (padrão OAuth2) e faz fallback sem ele caso o IPC omita
        attempts = [
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "authorization_code",
                "code": code,
            },
        ]
        for idx, form in enumerate(attempts):
            status, data = await asyncio.to_thread(self._post_oauth_token_sync, form)
            if 200 <= status < 300 and data.get("access_token"):
                return self._save_cached_token(client_id, data)
            err_txt = str(data.get("error_description") or data.get("error") or data)
            if idx == 0 and "redirect" in err_txt.lower():
                continue
            self.log.warning(
                "[Discord RPC] Falha na troca do código OAuth2 (HTTP %d): %s",
                status,
                err_txt,
            )
            return None
        return None

    async def _refresh_access_token(
        self,
        client_id: str,
        client_secret: str,
        refresh_token: str,
    ) -> Optional[dict]:
        form = {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        status, data = await asyncio.to_thread(self._post_oauth_token_sync, form)
        if 200 <= status < 300 and data.get("access_token"):
            self.log.info("[Discord RPC] Token OAuth2 renovado silenciosamente.")
            return self._save_cached_token(client_id, data)
        self.log.warning("[Discord RPC] Falha ao renovar token OAuth2 (HTTP %d): %s", status, data)
        return None

    # ------------------------------------------------------------------
    # Ciclo de Vida e Controle de Estado
    # ------------------------------------------------------------------

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._stop_event.clear()
            self._task = asyncio.create_task(self._run_loop(), name="discord-rpc-loop")

    async def stop(self) -> None:
        self._stop_event.set()
        self._close_pipe()
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    def _close_pipe(self) -> None:
        if self._pipe is not None:
            self._pipe.close()
            self._pipe = None
        for fut in list(self._pending.values()):
            if not fut.done():
                fut.set_exception(ConnectionError("Discord IPC encerrado"))
        self._pending.clear()

    async def _set_state(
        self,
        *,
        in_voice: Optional[bool] = None,
        muted: Optional[bool] = None,
        connected: Optional[bool] = None,
        force_notify: bool = False,
    ) -> None:
        old_in_voice = self._state.in_voice
        old_muted = self._state.muted

        if in_voice is not None:
            self._state.in_voice = in_voice
        if muted is not None:
            self._state.muted = muted
        if connected is not None:
            self._state.connected = connected

        changed = (
            self._state.in_voice != old_in_voice
            or self._state.muted != old_muted
        )
        if (changed or force_notify) and self._on_state_change is not None:
            try:
                await self._on_state_change(self._state.in_voice, self._state.muted)
            except Exception as exc:
                self.log.debug("[Discord RPC] Erro no callback de estado: %s", exc)

    async def _send_rpc(
        self,
        cmd: str,
        args: Optional[dict] = None,
        evt: Optional[str] = None,
        timeout: float = 8.0,
    ) -> dict:
        if self._pipe is None:
            raise ConnectionError("Discord IPC não conectado")
        nonce = uuid.uuid4().hex
        frame: dict = {"cmd": cmd, "nonce": nonce}
        if args is not None:
            frame["args"] = args
        if evt is not None:
            frame["evt"] = evt

        loop = asyncio.get_running_loop()
        fut: asyncio.Future[dict] = loop.create_future()
        self._pending[nonce] = fut
        try:
            self._pipe.write_frame(OP_FRAME, frame)
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            self._pending.pop(nonce, None)

    def _send_rpc_fire_and_forget(self, cmd: str, args: Optional[dict] = None, evt: Optional[str] = None) -> None:
        if self._pipe is None:
            return
        frame: dict = {"cmd": cmd, "nonce": uuid.uuid4().hex}
        if args is not None:
            frame["args"] = args
        if evt is not None:
            frame["evt"] = evt
        self._pipe.write_frame(OP_FRAME, frame)

    async def toggle_mute(self) -> Optional[bool]:
        """Alterna o mute do microfone exclusivamente dentro do Discord via RPC."""
        if not self._state.connected or self._pipe is None:
            self.log.warning(
                "[Discord RPC] Não conectado ao Discord — configure backend/discord_rpc.json e mantenha o Discord aberto."
            )
            return None

        target_mute = not self._state.muted
        try:
            resp = await self._send_rpc(
                "SET_VOICE_SETTINGS",
                args={"mute": target_mute},
                timeout=4.0,
            )
        except Exception as exc:
            self.log.warning("[Discord RPC] Falha ao alternar mute no Discord: %s", exc)
            return None

        if resp.get("evt") == "ERROR":
            err = (resp.get("data") or {}).get("message", resp.get("data"))
            self.log.warning("[Discord RPC] Discord recusou SET_VOICE_SETTINGS: %s", err)
            return None

        data = resp.get("data") or {}
        applied_mute = bool(data.get("mute", target_mute))
        await self._set_state(muted=applied_mute, force_notify=True)
        return applied_mute

    # ------------------------------------------------------------------
    # Loop Principal Assíncrono (Conexão, OAuth2, Push Events e Reconexão)
    # ------------------------------------------------------------------

    async def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            client_id, client_secret, redirect_uri = self._load_credentials()
            if not client_id or not client_secret:
                if not self._missing_creds_logged:
                    self._missing_creds_logged = True
                    self.log.info(
                        "[Discord RPC] Aguardando credenciais em '%s' (client_id e client_secret) para ativar botão de mute do Discord.",
                        self._creds_path,
                    )
                await asyncio.sleep(5.0)
                continue

            if time.monotonic() < self._auth_denied_until:
                await asyncio.sleep(3.0)
                continue

            pipe = _WindowsNamedPipe.connect_discord()
            if pipe is None:
                if self._state.in_voice or self._state.connected:
                    await self._set_state(in_voice=False, muted=False, connected=False)
                await asyncio.sleep(3.0)
                continue

            self._pipe = pipe
            try:
                await self._run_connected_session(client_id, client_secret, redirect_uri)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.log.info("[Discord RPC] Sessão encerrada (%s). Reconectando quando disponível...", exc)
            finally:
                self._close_pipe()
                if self._state.in_voice or self._state.connected:
                    await self._set_state(in_voice=False, muted=False, connected=False)

            await asyncio.sleep(3.0)

    async def _read_until_ready(self, timeout_s: float = 6.0) -> dict:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self._pipe is None:
                raise ConnectionError("Pipe fechada durante handshake")
            item = self._pipe.read_frame_nowait()
            if item is None:
                await asyncio.sleep(0.03)
                continue
            op, data = item
            if op == OP_CLOSE:
                raise ConnectionError(f"Discord fechou handshake: {data}")
            if op == OP_PING:
                self._pipe.write_frame(OP_PONG, data)
                continue
            if op == OP_FRAME and data.get("evt") == "READY":
                return data
            if op == OP_FRAME and data.get("evt") == "ERROR":
                raise ConnectionError(f"Erro no handshake Discord RPC: {data}")
        raise TimeoutError("Timeout aguardando READY do Discord IPC")

    async def _handle_incoming_frame(self, op: int, msg: dict) -> None:
        if op == OP_CLOSE:
            raise ConnectionError(f"Discord fechou IPC: {msg}")
        if op == OP_PING:
            if self._pipe is not None:
                self._pipe.write_frame(OP_PONG, msg)
            return
        if op != OP_FRAME:
            return

        nonce = msg.get("nonce")
        if nonce and nonce in self._pending:
            fut = self._pending.get(nonce)
            if fut is not None and not fut.done():
                fut.set_result(msg)

        cmd = msg.get("cmd")
        evt = msg.get("evt")
        data = msg.get("data")

        if cmd == "DISPATCH" and evt == "VOICE_CHANNEL_SELECT":
            channel_id = data.get("channel_id") if isinstance(data, dict) else None
            in_voice = bool(channel_id)
            was_in_voice = self._state.in_voice
            self.log.info(
                "[Discord RPC] Voz -> %s",
                f"EM CALL (channel_id={channel_id})" if in_voice else "FORA DE CALL",
            )
            await self._set_state(in_voice=in_voice)
            if in_voice and not was_in_voice:
                # Garante estado exato do mute ao entrar na call
                self._send_rpc_fire_and_forget("GET_VOICE_SETTINGS")
            return

        if cmd == "DISPATCH" and evt == "VOICE_SETTINGS_UPDATE":
            if isinstance(data, dict) and "mute" in data:
                muted = bool(data.get("mute", False))
                self.log.info(
                    "[Discord RPC] Microfone Discord -> %s",
                    "MUTADO" if muted else "ATIVO",
                )
                await self._set_state(muted=muted)
            return

        if cmd == "GET_SELECTED_VOICE_CHANNEL" and evt != "ERROR":
            in_voice = isinstance(data, dict) and bool(data.get("id"))
            await self._set_state(in_voice=in_voice)
            return

        if cmd in ("GET_VOICE_SETTINGS", "SET_VOICE_SETTINGS") and evt != "ERROR":
            if isinstance(data, dict) and "mute" in data:
                await self._set_state(muted=bool(data.get("mute", False)))

    async def _reader_task(self) -> None:
        while not self._stop_event.is_set():
            if self._pipe is None:
                return
            item = self._pipe.read_frame_nowait()
            if item is None:
                await asyncio.sleep(0.05)
                continue
            op, msg = item
            await self._handle_incoming_frame(op, msg)

    async def _authenticate_session(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ) -> bool:
        token_info = self._load_cached_token(client_id)

        # 1. Renova token em cache se estiver expirando
        if token_info and time.time() >= float(token_info.get("expires_at", 0)):
            ref_tok = str(token_info.get("refresh_token", "")).strip()
            if ref_tok:
                token_info = await self._refresh_access_token(client_id, client_secret, ref_tok)
            else:
                token_info = None

        # 2. Tenta autenticar com o access_token em cache
        if token_info and token_info.get("access_token"):
            resp = await self._send_rpc(
                "AUTHENTICATE",
                args={"access_token": token_info["access_token"]},
                timeout=8.0,
            )
            if resp.get("evt") != "ERROR":
                return True

            # Token inválido/revogado -> tenta refresh antes de pedir autorização nova
            ref_tok = str(token_info.get("refresh_token", "")).strip()
            if ref_tok:
                refreshed = await self._refresh_access_token(client_id, client_secret, ref_tok)
                if refreshed and refreshed.get("access_token"):
                    resp2 = await self._send_rpc(
                        "AUTHENTICATE",
                        args={"access_token": refreshed["access_token"]},
                        timeout=8.0,
                    )
                    if resp2.get("evt") != "ERROR":
                        return True
            self._clear_cached_token()

        # 3. Primeira autorização (ou revogada): abre pop-up nativo de confirmação no Discord
        self.log.info(
            "[Discord RPC] Solicitando autorização única dentro do aplicativo Discord (clique em 'Autorizar')..."
        )
        auth_code: Optional[str] = None
        for scopes in (PRIMARY_SCOPES, FALLBACK_SCOPES):
            resp = await self._send_rpc(
                "AUTHORIZE",
                args={"client_id": client_id, "scopes": scopes},
                timeout=90.0,
            )
            if resp.get("evt") != "ERROR":
                auth_code = str((resp.get("data") or {}).get("code", "")).strip()
                break

            err_data = resp.get("data") or {}
            err_code = err_data.get("code")
            err_msg = str(err_data.get("message", err_data))
            if err_code == 5000 or "denied" in err_msg.lower() or "cancel" in err_msg.lower():
                self.log.warning(
                    "[Discord RPC] Autorização recusada no Discord. Nova tentativa em 60s."
                )
                self._auth_denied_until = time.monotonic() + 60.0
                return False
            if "scope" in err_msg.lower() and scopes == PRIMARY_SCOPES:
                self.log.info("[Discord RPC] Tentando fallback de escopo ['rpc']...")
                continue
            self.log.warning("[Discord RPC] Erro em AUTHORIZE: %s", err_msg)
            self._auth_denied_until = time.monotonic() + 30.0
            return False

        if not auth_code:
            return False

        token_info = await self._exchange_code_for_token(
            client_id, client_secret, auth_code, redirect_uri
        )
        if not token_info or not token_info.get("access_token"):
            self._auth_denied_until = time.monotonic() + 30.0
            return False

        resp_auth = await self._send_rpc(
            "AUTHENTICATE",
            args={"access_token": token_info["access_token"]},
            timeout=8.0,
        )
        if resp_auth.get("evt") == "ERROR":
            self.log.warning("[Discord RPC] Erro em AUTHENTICATE: %s", resp_auth.get("data"))
            self._clear_cached_token()
            return False
        return True

    async def _run_connected_session(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ) -> None:
        assert self._pipe is not None
        self.log.info("[Discord RPC] Conectado ao pipe %s. Iniciando handshake...", self._pipe.path)
        self._pipe.write_frame(OP_HANDSHAKE, {"v": 1, "client_id": client_id})
        await self._read_until_ready()

        reader = asyncio.create_task(self._reader_task(), name="discord-rpc-reader")
        try:
            ok = await self._authenticate_session(client_id, client_secret, redirect_uri)
            if not ok:
                return

            # Assina eventos push em tempo real (latência zero)
            await self._send_rpc("SUBSCRIBE", evt="VOICE_CHANNEL_SELECT", timeout=5.0)
            await self._send_rpc("SUBSCRIBE", evt="VOICE_SETTINGS_UPDATE", timeout=5.0)

            # Leitura inicial do canal de voz e estado do microfone no Discord
            ch_resp = await self._send_rpc("GET_SELECTED_VOICE_CHANNEL", timeout=5.0)
            vs_resp = await self._send_rpc("GET_VOICE_SETTINGS", timeout=5.0)

            ch_data = ch_resp.get("data")
            vs_data = vs_resp.get("data") or {}
            in_voice = isinstance(ch_data, dict) and bool(ch_data.get("id"))
            muted = bool(vs_data.get("mute", False))

            await self._set_state(
                in_voice=in_voice,
                muted=muted,
                connected=True,
                force_notify=True,
            )
            self.log.info(
                "[Discord RPC] Pronto! Voz: %s | Mic Discord: %s",
                "EM CALL" if in_voice else "fora de call",
                "MUTADO" if muted else "ATIVO",
            )

            # Mantém sessão viva monitorando o reader e fazendo sanity-check suave a cada 15s
            last_check = time.monotonic()
            while not self._stop_event.is_set() and not reader.done():
                await asyncio.sleep(0.5)
                if (time.monotonic() - last_check) >= 15.0:
                    last_check = time.monotonic()
                    self._send_rpc_fire_and_forget("GET_SELECTED_VOICE_CHANNEL")

            if reader.done() and not reader.cancelled():
                exc = reader.exception()
                if exc is not None:
                    raise exc
        finally:
            if not reader.done():
                reader.cancel()
                try:
                    await reader
                except asyncio.CancelledError:
                    pass


if __name__ == "__main__":
    # Teste rápido de diagnóstico via linha de comando
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log = logging.getLogger("discord_rpc_test")
    pipe = _WindowsNamedPipe.connect_discord()
    if pipe:
        log.info("Pipe do Discord encontrado: %s", pipe.path)
        pipe.close()
    else:
        log.info("Nenhum pipe Discord IPC ativo no momento (Discord fechado).")
