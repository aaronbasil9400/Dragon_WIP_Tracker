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
    def test_empty_requires_confirmation(self):
        with self.assertRaises(ValueError):
            self.sync(snapshot(queue="HFQA"))
    def test_stale_update(self):
        self.sync(snapshot())
        with self.assertRaises(ValueError):
            t.change(self.state,"update",{"version":0},PN)

if __name__ == "__main__":
    unittest.main()
