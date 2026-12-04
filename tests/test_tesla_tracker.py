import unittest
import tesla_tracker as t

PN = "630-036-30"
def snapshot(pn=PN, queue="OTC_TEST"):
    return "CustAssy,SerialNo,WorkOrder,Last State\n"+pn+",SYNTH001,WO1,"+queue

class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.state = {"units": {}, "events": [], "version": 0}
    def sync(self, raw):
        t.change(self.state,"sync",{"raw":raw,"version":self.state["version"]},PN)
    def test_preserve_actual_status(self):
        self.sync(snapshot())
        t.change(self.state,"update",{"version":1,"sn":"SYNTH001","status":"PASS","tech":"Synthetic"},PN)
        self.sync(snapshot())
        self.assertEqual(self.state["units"]["SYNTH001"]["status"],"PASS")
    def test_wrong_pn(self):
        with self.assertRaises(ValueError):
            self.sync(snapshot("630-036-32"))
    def test_status_and_remark_can_be_saved_independently(self):
        self.sync(snapshot())
        unit = self.state["units"]["SYNTH001"]
        t.change(self.state, "update", {"version": 1, "sn": "SYNTH001", "status": "PASS"}, PN)
        self.assertEqual((unit["status"], unit["tech"], unit["note"]), ("PASS", "", ""))

        t.change(self.state, "update", {"version": 2, "sn": "SYNTH001", "note": "Checked"}, PN)
        self.assertEqual((unit["status"], unit["tech"], unit["note"]), ("PASS", "", "Checked"))

        t.change(self.state, "update", {"version": 3, "sn": "SYNTH001", "status": "PENDING"}, PN)
        self.assertEqual((unit["status"], unit["note"]), ("PENDING", "Checked"))
    def test_empty_requires_confirmation(self):
        with self.assertRaises(ValueError):
            self.sync(snapshot(queue="HFQA"))
    def test_stale_update(self):
        self.sync(snapshot())
        with self.assertRaises(ValueError):
            t.change(self.state,"update",{"version":0},PN)

    def test_pv_follows_otc_for_every_product(self):
        for pn in t.PRODUCTS:
            with self.subTest(pn=pn):
                state = {"units": {}, "events": [], "version": 0}
                t.change(state, "sync", {"raw": snapshot(pn), "version": 0}, pn)
                unit = state["units"]["SYNTH001"]
                unit.pop("pv_status")  # Existing OTC-only records have no PV field.
                update = {"sn": "SYNTH001", "station": "PV", "status": "PASS"}
                with self.assertRaisesRegex(ValueError, "OTC must PASS"):
                    t.change(state, "update", {**update, "version": 1}, pn)
                t.change(state, "update", {**update, "station": "OTC_TEST", "version": 1}, pn)
                t.change(state, "update", {**update, "version": 2}, pn)
                t.change(state, "sync", {"raw": snapshot(pn), "version": 3}, pn)
                self.assertEqual((unit["status"], unit["pv_status"]), ("PASS", "PASS"))
                t.change(state, "update", {
                    **update, "station": "OTC_TEST", "status": "VERIFY", "version": 4,
                }, pn)
                self.assertEqual((unit["status"], unit["pv_status"]), ("VERIFY", "PENDING"))
                self.assertTrue(any(event.get("station") == "PV" and event["action"] == "auto_clear"
                                    for event in state["events"]))

if __name__ == "__main__":
    unittest.main()
