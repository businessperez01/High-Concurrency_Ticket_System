import asyncio
import importlib
import os
import tempfile
import unittest
from datetime import datetime, timezone

from fastapi.testclient import TestClient

import app.api.routes.events as events_module
import app.api.routes.holds as holds_module
import app.db.base as base_module
import app.db.init_db as init_db_module
import app.db.session as session_module
import app.main as main_module
import app.models.booking as booking_module
import app.models.event as event_module
import app.models.seat as seat_module
import app.models.seat_hold as seat_hold_module
import app.models.ticket_item as ticket_item_module
import app.models.user as user_module
from app.models.event import Event
from app.models.seat import Seat
from app.models.user import User


class HoldApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.temp_dir.name, "test.db")
        os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{cls.db_path}"

        import app.core.config as config_module

        importlib.reload(config_module)
        importlib.reload(base_module)
        importlib.reload(event_module)
        importlib.reload(seat_module)
        importlib.reload(user_module)
        importlib.reload(booking_module)
        importlib.reload(seat_hold_module)
        importlib.reload(ticket_item_module)
        importlib.reload(init_db_module)
        importlib.reload(session_module)
        importlib.reload(events_module)
        importlib.reload(holds_module)
        importlib.reload(main_module)

        asyncio.run(init_db_module.init_db())
        cls.client = TestClient(main_module.app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.__exit__(None, None, None)
        asyncio.run(base_module.engine.dispose())
        cls.temp_dir.cleanup()

    def test_create_hold_for_available_seat(self) -> None:
        async def seed_data() -> tuple[int, int, int]:
            async with base_module.AsyncSessionLocal() as session:
                user = User(email="holder@example.com", full_name="Hold Tester")
                event = Event(
                    title="Launch Night",
                    description="A test event",
                    starts_at=datetime(2026, 8, 1, 20, 0, tzinfo=timezone.utc),
                    venue="Arena",
                )
                seat = Seat(
                    event=event,
                    section="GA",
                    row_label="A",
                    seat_number=2,
                    price_cents=12000,
                )
                session.add_all([user, event, seat])
                await session.commit()
                await session.refresh(user)
                await session.refresh(event)
                await session.refresh(seat)
                return user.id, event.id, seat.id

        user_id, event_id, seat_id = asyncio.run(seed_data())

        response = self.client.post(
            "/holds",
            json={
                "user_id": user_id,
                "event_id": event_id,
                "seat_id": seat_id,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["seat_id"], seat_id)
        self.assertEqual(payload["user_id"], user_id)
        self.assertEqual(payload["status"], "active")


if __name__ == "__main__":
    unittest.main()
