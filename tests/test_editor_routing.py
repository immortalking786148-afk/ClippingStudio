import unittest
from studio import routing, transcript


class EditorRoutingTests(unittest.TestCase):
    def test_excerpt(self):
        rows = [{"w":"outside","s":1,"e":2}, {"w":"inside","s":4,"e":4.5},
                {"w":"bad","s":float("nan"),"e":6}, {"w":"tail","s":5,"e":7}]
        self.assertEqual([r["w"] for r in transcript.excerpt(rows, 3, 6)], ["inside","tail"])
        self.assertEqual(len(transcript.excerpt(rows, 3, 6, limit=1)), 1)

    def test_routing(self):
        models = ["larger", "smaller"]
        card = {"total_mib":6144,"used_mib":3000}
        self.assertEqual(routing.order(models,[card],4096,True,True), ["smaller","larger"])
        self.assertEqual(routing.order(models,[card],4096,True,False), models)
        self.assertEqual(routing.order(models,[card],4096,False,True), models)
        self.assertEqual(routing.order(models,[],4096,True,True), models)
        self.assertEqual(routing.order(models,[card],1000,True,True), models)


if __name__ == "__main__":
    unittest.main()
