import unittest
from collections import Counter
from fastapi.testclient import TestClient
from generate import orders
from model import distance,plan,clusters,eta,train_eta
from api import app

class RouteTests(unittest.TestCase):
    def test_distance(self):
        self.assertAlmostEqual(distance((0,0),(0,1)),111.195,places=2)
        self.assertEqual(distance((43,-79),(43,-79)),0)
        self.assertAlmostEqual(distance((43,-79),(44,-80)),distance((44,-80),(43,-79)))

    def test_coverage_and_capacity(self):
        data=orders()
        for capacity in (10,30,50,100):
            p=plan(data,capacity)
            for key in ('baseline','optimized'):
                self.assertEqual(Counter(i for r in p[key] for i in r['stops']),Counter(data.id))
                self.assertTrue(all(r['units']<=capacity for r in p[key]))
            self.assertLessEqual(p['optimized_km'],p['baseline_km']+1e-8)

    def test_reproducible(self):
        self.assertEqual(plan(orders(),50),plan(orders(),50))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            plan(orders(),0)

    def test_clusters(self):
        self.assertEqual(len(clusters(orders())),60)
        self.assertEqual(len(set(clusters(orders()))),3)

    def test_eta(self):
        self.assertGreater(eta(50,8,True),eta(50,8,False))
        self.assertLess(train_eta()[1]['model_mae'],train_eta()[1]['baseline_mae'])

    def test_api(self):
        c=TestClient(app)
        self.assertEqual(c.get('/health').status_code,200)
        self.assertEqual(c.get('/').status_code,200)
        self.assertEqual(c.get('/metrics').status_code,200)
        self.assertEqual(c.get('/plan?capacity=1').status_code,422)
        p=c.get('/plan?capacity=30').json()
        self.assertEqual(len(p['orders']),60)
        self.assertLessEqual(p['optimized_km'],p['baseline_km']+1e-8)

    def test_dashboard_contract(self):
        response = TestClient(app).get('/')
        self.assertIn('charset=utf-8', response.headers['content-type'].lower())
        for element in ('distance-bars', 'cost-bars', 'vehicle', 'route-summary', 'manifest', 'metrics'):
            self.assertIn(f'id="{element}"', response.text)
        plan = TestClient(app).get('/plan?capacity=30&rush=true&cost_per_km=1.2').json()
        self.assertTrue(plan['rush'])
        for route in plan['optimized']:
            self.assertLessEqual(route['units'], 30)
            self.assertAlmostEqual(route['distance_cost'], route['distance_km'] * 1.2)
