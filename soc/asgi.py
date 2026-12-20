import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "soc.settings")
from django.core.asgi import get_asgi_application

http = get_asgi_application()
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator
from channels.routing import ProtocolTypeRouter


class Feed(AsyncWebsocketConsumer):
    async def connect(self):
        if not self.scope["user"].is_authenticated:
            return await self.close()
        await self.channel_layer.group_add("soc", self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard("soc", self.channel_name)

    async def refresh(self, event):
        await self.send("refresh")


application = ProtocolTypeRouter(
    {
        "http": http,
        "websocket": AllowedHostsOriginValidator(AuthMiddlewareStack(Feed.as_asgi())),
    }
)
