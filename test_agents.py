import unittest
from decimal import Decimal
from fastapi.testclient import TestClient
from app import app
from agents import EventRequest, _demo_plan, hard_checks

class EventForgeTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.event = EventRequest(event_type="College fest", date="2027-02-10", budget=Decimal("50000"), guests=150)
    def test_homepage(self):
        response=self.client.get("/")
        self.assertEqual(response.status_code,200)
        self.assertIn("EventForge AI",response.text)
    def test_health(self):
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
    def test_demo_plan_budget(self):
        plan=_demo_plan(self.event)
        self.assertEqual(sum(Decimal(str(x["amount"])) for x in plan["budget"]),Decimal("50000.00"))
        self.assertEqual(hard_checks(plan,self.event.budget),[])
    def test_plan_endpoint_demo(self):
        response=self.client.post("/plan",json={"event_type":"College fest","date":"2027-02-10","budget":50000,"guests":150,"venue_type":"Indoor","notes":""})
        self.assertEqual(response.status_code,200)
        self.assertIn("plan",response.json())
    def test_invalid_date(self):
        response=self.client.post("/plan",json={"event_type":"Fest","date":"not-a-date","budget":50000,"guests":150})
        self.assertEqual(response.status_code,422)

if __name__=="__main__": unittest.main()
