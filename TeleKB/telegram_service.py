from telethon import TelegramClient
from telethon.tl.types import (
    Channel,
    Chat,
    MessageMediaPhoto,
    PeerChannel,
    Photo,
    PhotoCachedSize,
    PhotoSize,
    PhotoSizeProgressive,
)
import asyncio
import threading
from typing import List, Optional
from .config import Config

class TelegramService:
    def __init__(self):
        # We start looking immediately? No, wait for connect.
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._start_loop, daemon=True)
        self.thread.start()
        
        # Create client inside the loop context if possible, or just attach later?
        # Telethon client usually prefers being created in the loop.
        # So we should create it inside the loop.
        self.client = None
        
        # Future to wait for client creation
        self._client_ready = threading.Event()
        asyncio.run_coroutine_threadsafe(self._init_client(), self.loop)
        
        self.is_connected = False

    def _start_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def _init_client(self):
        self.client = TelegramClient(
            'telekb_session',
            Config.API_ID,
            Config.API_HASH,
            loop=self.loop,
            receive_updates=False,
        )
        self._client_ready.set()

    def _wait_client(self):
        self._client_ready.wait()
        return self.client

    async def _ensure_connected(self) -> bool:
        if not self.client:
            return False
        if not self.client.is_connected():
            await self.client.connect()
        if not self.is_connected:
            if await self.client.is_user_authorized():
                self.is_connected = True
        return self.is_connected

    async def _disconnect_coro(self):
        if self.client and self.client.is_connected():
            await self.client.disconnect()
        self.is_connected = False

    def disconnect(self):
        if not self._client_ready.is_set() or self.loop.is_closed():
            self.is_connected = False
            return
        try:
            future = asyncio.run_coroutine_threadsafe(self._disconnect_coro(), self.loop)
            future.result(timeout=10)
        except Exception as e:
            print(f"Disconnect error: {e}")
            self.is_connected = False

    def close(self):
        """Disconnect Telegram client and stop background asyncio event loop."""
        self.disconnect()
        if self.client and getattr(self.client, "session", None):
            try:
                self.client.session.close()
            except Exception as e:
                print(f"Session close error: {e}")
        if not self.loop.is_closed():
            try:
                self.loop.call_soon_threadsafe(self.loop.stop)
            except RuntimeError:
                pass
        if self.thread.is_alive():
            self.thread.join(timeout=3)
        if not self.loop.is_closed():
            try:
                self.loop.close()
            except RuntimeError:
                pass

    async def _connect_coro(self, phone_callback, code_callback, password_callback):
        if not self.client.is_connected():
            await self.client.connect()
        if not await self.client.is_user_authorized():
            if phone_callback:
                try:
                    await self.client.start(
                        phone=phone_callback,
                        code_callback=code_callback,
                        password=password_callback
                    )
                except Exception as e:
                    print(f"Login failed: {e}")
                    return False
            else:
                return False
        self.is_connected = True
        return True

    def connect(self, phone_callback=None, code_callback=None, password_callback=None):
        self._wait_client()
        future = asyncio.run_coroutine_threadsafe(
            self._connect_coro(phone_callback, code_callback, password_callback), 
            self.loop
        )
        return future.result()

    async def _get_subscribed_channels_coro(self, include_groups):
        if not await self._ensure_connected():
            return []

        dialogs = await self.client.get_dialogs()
        results = []
        for d in dialogs:
            entity = d.entity
            if isinstance(entity, Channel):
                if entity.megagroup:
                     if include_groups:
                         results.append(entity)
                else:
                     results.append(entity)
            elif isinstance(entity, Chat):
                if include_groups:
                    results.append(entity)
        return results

    def get_subscribed_channels(self, include_groups=False):
        self._wait_client()
        future = asyncio.run_coroutine_threadsafe(
            self._get_subscribed_channels_coro(include_groups), 
            self.loop
        )
        return future.result()

    async def _fetch_messages_coro(self, channel_id, min_id, limit):
        if not await self._ensure_connected():
            return [], None
             
        entity = None
        try:
            entity = await self.client.get_entity(PeerChannel(channel_id))
        except Exception:
            try:
                entity = await self.client.get_entity(channel_id)
            except Exception as e:
                print(f"Entity error {channel_id}: {e}")
                return [], None

        current_title = getattr(entity, 'title', None)

        messages = []
        async for msg in self.client.iter_messages(entity, min_id=min_id, limit=limit, reverse=True): 
            if msg.message: 
                messages.append(msg)
        return messages, current_title

    def fetch_messages(self, channel_id, min_id=0, limit=None):
        self._wait_client()
        future = asyncio.run_coroutine_threadsafe(
            self._fetch_messages_coro(channel_id, min_id, limit), 
            self.loop
        )
        return future.result()

    async def _get_channel_title_coro(self, channel_id):
        if not await self._ensure_connected():
            return None

        try:
            entity = await self.client.get_entity(PeerChannel(channel_id))
            return getattr(entity, 'title', None)
        except Exception:
            try:
                entity = await self.client.get_entity(channel_id)
                return getattr(entity, 'title', None)
            except Exception as e:
                print(f"Get channel title error {channel_id}: {e}")
                return None

    def get_channel_title(self, channel_id):
        self._wait_client()
        future = asyncio.run_coroutine_threadsafe(
            self._get_channel_title_coro(channel_id), 
            self.loop
        )
        return future.result()

    async def _get_latest_id_coro(self, channel_id):
        if not await self._ensure_connected():
            return 0

        try:
            entity = await self.client.get_entity(PeerChannel(channel_id))
            msgs = await self.client.get_messages(entity, limit=1)
            if msgs:
                return msgs[0].id
            return 0
        except Exception as e:
            print(f"Latest ID error {channel_id}: {e}")
            return 0

    def get_latest_message_id(self, channel_id):
        self._wait_client()
        future = asyncio.run_coroutine_threadsafe(
            self._get_latest_id_coro(channel_id), 
            self.loop
        )
        return future.result()

    @staticmethod
    def select_photo_size(photo, max_size_bytes: Optional[int] = None) -> dict:
        """Select the largest usable photo size within max_size_bytes, or skip if none fits."""
        if isinstance(photo, MessageMediaPhoto):
            photo = photo.photo
        if not isinstance(photo, Photo) or not getattr(photo, "sizes", None):
            return {
                "status": "no_usable_size",
                "thumb_type": None,
                "selected_bytes": None,
                "original_bytes": None,
                "smallest_bytes": None,
            }

        candidates = []
        for s in photo.sizes:
            thumb_type = getattr(s, "type", None)
            if not thumb_type:
                continue
            if isinstance(s, PhotoSize):
                byte_size = s.size
            elif isinstance(s, PhotoSizeProgressive):
                byte_size = max(s.sizes) if s.sizes else 0
            elif isinstance(s, PhotoCachedSize):
                byte_size = len(s.bytes) if getattr(s, "bytes", None) else 0
            else:
                # Skip PhotoStrippedSize, PhotoPathSize, PhotoSizeEmpty, VideoSize, etc.
                continue

            if byte_size > 0:
                candidates.append((thumb_type, byte_size))

        if not candidates:
            return {
                "status": "no_usable_size",
                "thumb_type": None,
                "selected_bytes": None,
                "original_bytes": None,
                "smallest_bytes": None,
            }

        largest_type, largest_bytes = max(candidates, key=lambda item: item[1])

        if max_size_bytes is None or largest_bytes <= max_size_bytes:
            return {
                "status": "original",
                "thumb_type": largest_type,
                "selected_bytes": largest_bytes,
                "original_bytes": largest_bytes,
                "smallest_bytes": None,
            }

        within_limit = [(t, b) for t, b in candidates if b <= max_size_bytes]
        if within_limit:
            best_type, best_bytes = max(within_limit, key=lambda item: item[1])
            return {
                "status": "downsized",
                "thumb_type": best_type,
                "selected_bytes": best_bytes,
                "original_bytes": largest_bytes,
                "smallest_bytes": None,
            }

        _, smallest_bytes = min(candidates, key=lambda item: item[1])
        return {
            "status": "skipped",
            "thumb_type": None,
            "selected_bytes": None,
            "original_bytes": largest_bytes,
            "smallest_bytes": smallest_bytes,
        }

    async def _download_media_coro(self, message, output_path, thumb=None):
        if not await self._ensure_connected():
            return None

        try:
            path = await self.client.download_media(message, file=output_path, thumb=thumb)
            return path
        except Exception as e:
            print(f"Download media error: {e}")
            return None

    def download_media(self, message, output_path, thumb=None):
        self._wait_client()
        future = asyncio.run_coroutine_threadsafe(
            self._download_media_coro(message, output_path, thumb=thumb), 
            self.loop
        )
        return future.result()

