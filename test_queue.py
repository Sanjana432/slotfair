from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from queue_db import connect, offer, reply
from scenario import initialize, run


class QueueTests(unittest.TestCase):
    def test_expiry_boundary_and_same_slot_reoffer(self):
        with closing(connect(":memory:")) as db:
            initialize(db)
            first = offer(db,"S-21",10,10)
            self.assertEqual(first[1:], ("R-102",20))
            self.assertEqual(reply(db,first[0],"R-101",19,True),"Unknown offer")
            self.assertEqual(reply(db,first[0],first[1],20,True),"Expired")
            second = offer(db,"S-21",20,10)
            self.assertEqual(second[1],"R-103")
            self.assertEqual(reply(db,second[0],second[1],20,True),"Booked")
            self.assertEqual(reply(db,second[0],second[1],99,False),"Booked")

    def test_concurrent_dispatch_is_idempotent_on_shared_file(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/"booking.db"
            with closing(connect(path)) as db:
                initialize(db)
            start = Barrier(2)
            def dispatch():
                with closing(connect(path)) as db:
                    start.wait(timeout=4)
                    return offer(db,"S-21",10,10)
            with ThreadPoolExecutor(max_workers=2) as pool:
                one, two = pool.submit(dispatch), pool.submit(dispatch)
                self.assertEqual(one.result(),two.result())
            with closing(connect(path)) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM offers").fetchone()[0],1)

    def test_fixture_keeps_first_incompatible_request_for_later_slot(self):
        report = run({"response":"late","timeout":"10"})
        self.assertEqual(report["table"]["rows"], [
            ("S-21","R-102",20,"Expired"), ("S-21","R-103",35,"Booked"), ("S-22","R-101",35,"Booked"),
        ])
