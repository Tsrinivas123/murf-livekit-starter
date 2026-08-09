from livekit.agents.voice.room_io.room_io import RoomIO
import inspect

print("RoomIO attributes:")
for name, value in inspect.getmembers(RoomIO):
    if not name.startswith("_"):
        print(f"  {name}: {value}")
