import asyncio
import importlib
import os
import tempfile
import unittest

from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test.db"

import app.api.routes.events as events_module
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
from app.models.seat import Seat


class EventApiTests(unittest.TestCase):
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
        importlib.reload(main_module)

        asyncio.run(init_db_module.init_db())
        cls.client = TestClient(main_module.app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.__exit__(None, None, None)
        asyncio.run(base_module.engine.dispose())
        cls.temp_dir.cleanup()

    def test_create_event_and_list_seats(self) -> None:
        async def seed_seats(event_id: int) -> None:
            async with base_module.AsyncSessionLocal() as session:
                seat = Seat(
                    event_id=event_id,
                    section="VIP",
                    row_label="A",
                    seat_number=1,
                    price_cents=15000,
                )
                session.add(seat)
                await session.commit()

        response = self.client.post(
            "/events",
            json={
                "title": "Summer Festival",
                "description": "A high-energy live concert",
                "starts_at": "2026-08-01T20:00:00Z",
                "venue": "Arena One",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["title"], "Summer Festival")

        event_id = payload["id"]
        asyncio.run(seed_seats(event_id))

        seats_response = self.client.get(f"/events/{event_id}/seats")
        self.assertEqual(seats_response.status_code, 200)
        seats_payload = seats_response.json()
        self.assertEqual(len(seats_payload), 1)
        self.assertEqual(seats_payload[0]["section"], "VIP")


if __name__ == "__main__":
    unittest.main()
