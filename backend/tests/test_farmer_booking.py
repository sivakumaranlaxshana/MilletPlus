"""Isolated API integration tests: no real MySQL, gateway, email or AI calls."""
import os
os.environ.update(DB_USER="test", DB_PASSWORD="test", DB_NAME="test",
    JWT_SECRET_KEY="not-a-real-key-for-local-tests-only", PAYHERE_SANDBOX="true",
    PAYHERE_MERCHANT_ID="123456", PAYHERE_MERCHANT_SECRET="test-secret",
    PAYHERE_PUBLIC_BACKEND_URL="https://backend.example.com", FRONTEND_URL="https://frontend.example.com")
import unittest
from unittest.mock import patch, MagicMock
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import Base, get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.farm import Farm
from app.models.crop_cycle import CropCycle
from app.models.crop_variety import CropVariety
from app.models.harvest import Harvest
from app.models.stock import HarvestStock
from app.models.order import Order
from app.models.order_payment import OrderPayment
from app.models.notification import Notification
from app.services.payhere_gateway import md5_upper


class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        self.actor = 1
        def database():
            with self.sessions() as session:
                yield session
        def actor():
            with self.sessions() as session:
                return session.get(User, self.actor)
        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = actor
        self.client = TestClient(app)
        with self.sessions() as db:
            for i, role in [(1,"farmer"),(2,"farmer"),(3,"admin"),(4,"buyer"),(5,"admin")]:
                db.add(User(id=i, name=f"User {i}", phone=f"070000000{i}", password_hash="unused", role=role, is_active=True))
            db.add(CropVariety(id=1, name="Finger Millet", growth_schedule=[{"start_day":0,"label":"Early (test schedule)"},{"start_day":10,"label":"Later (test schedule)"}]))
            db.commit()
        self.today = date.today()
        self.planted = self.today - timedelta(days=20)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def post(self, path, data, code=201):
        result = self.client.post(path, json=data)
        self.assertEqual(result.status_code, code, result.text)
        return result.json()

    def farm(self):
        return self.post("/farms", dict(name="My Farm", district="Jaffna", location="Karainagar", area_acres="2.00",
            land_type="upland", equipment="Tractor (rented)", water_source="Well"))

    def crop(self, farm_id, area="1.00"):
        return self.post("/crop-cycles", dict(farm_id=farm_id, variety_id=1, planting_date=str(self.planted),
            planted_area_acres=area, soil_type="Loam", irrigation_method="Drip",
            expected_harvest_date=str(self.today+timedelta(days=40)), expected_quantity_kg="120.00"))

    def harvest(self, crop_id):
        return self.post("/harvests", dict(crop_cycle_id=crop_id, harvest_date=str(self.today), total_quantity_kg="100.00",
            product_form="grain", packing_details="Sealed food-grade bag", pack_size_kg="5.00",
            moisture_percent="12.00", moisture_tested_on=str(self.today)))

    def order(self, plan="booking_plus_full"):
        f = self.farm(); c = self.crop(f["id"]); h = self.harvest(c["id"])
        with self.sessions() as db:
            harvest = db.get(Harvest, h["id"]); harvest.status="approved"
            stock = HarvestStock(harvest_id=h["id"], received_quantity_kg=Decimal("100"), received_date=self.today,
                received_by=3, quantity_on_hand=Decimal("100"), reserved_quantity=Decimal("0"), selling_price_per_kg=Decimal("500"), is_active=True)
            db.add(stock); db.commit(); stock_id=stock.id
        self.actor=4
        order = self.post("/orders", dict(request_key=str(uuid4()), payment_plan=plan, recipient_name="Buyer Name", phone="0771234567",
            delivery_address="Jaffna delivery address", items=[dict(stock_id=stock_id, quantity_kg="10.00", expected_unit_price="500.00")]))
        return order, stock_id

    def payment(self, order):
        return self.post(f'/orders/{order["id"]}/payments', dict(request_key=str(uuid4())), 200)

    def checkout(self, order, payment):
        return self.post(f'/orders/{order["id"]}/payments/{payment["id"]}/checkout', dict(first_name="Buyer",last_name="Name",email="buyer@example.com",city="Jaffna"),200)

    def callback(self, checkout, code="2", provider=None, amount=None, signature=None):
        fields=checkout["fields"]
        values=dict(merchant_id="123456", order_id=fields["order_id"], payment_id=provider or "gw-"+str(checkout["payment_id"]),
            payhere_amount=amount or fields["amount"], payhere_currency="LKR", status_code=code)
        values["md5sig"]=signature or md5_upper(values["merchant_id"]+values["order_id"]+values["payhere_amount"]+"LKR"+code+md5_upper("test-secret"))
        return self.client.post("/payhere/notify", data=values)

    def test_farm_fields_capacity_and_dynamic_stage(self):
        f=self.farm(); c=self.crop(f["id"], "1.50")
        self.assertEqual(c["growth_stage"], "Later (test schedule)")
        self.assertGreaterEqual(c["age_days"],20)
        result=self.client.post("/crop-cycles",json=dict(farm_id=f["id"],variety_id=1,planting_date=str(self.planted),planted_area_acres="1.00",soil_type="Loam",irrigation_method="Drip"))
        self.assertEqual(result.status_code,409,result.text)
        result=self.client.patch(f'/farms/{f["id"]}',json={"area_acres":"1.00"})
        self.assertEqual(result.status_code,409,result.text)
        self.assertEqual(self.client.patch(f'/crop-cycles/{c["id"]}',json={"is_closed":True}).status_code,200)
        self.crop(f["id"],"1.00")
        self.actor=2
        self.assertEqual(self.client.get(f'/farms/{f["id"]}').status_code,404)
        self.assertEqual(self.client.patch(f'/crop-cycles/{c["id"]}',json={"is_closed":False}).status_code,404)

    def test_notification_fanout_read_ownership_review(self):
        f=self.farm(); c=self.crop(f["id"]); h=self.harvest(c["id"])
        self.actor=3; inbox=self.client.get("/notifications").json()
        self.assertEqual(inbox["unread_count"],1)
        notice=inbox["rows"][0]
        self.assertEqual(self.client.patch(f'/notifications/{notice["id"]}/read').status_code,200)
        self.assertEqual(self.client.get("/notifications").json()["unread_count"],0)
        self.actor=5
        self.assertEqual(self.client.patch(f'/notifications/{notice["id"]}/read').status_code,404)
        self.assertEqual(self.client.get("/notifications").json()["unread_count"],1)
        self.actor=3
        result=self.client.patch(f'/admin/harvests/{h["id"]}/review',json={"status":"approved"})
        self.assertEqual(result.status_code,200,result.text)
        self.actor=1
        self.assertEqual(self.client.get("/notifications").json()["unread_count"],1)
        self.assertEqual(self.client.patch(f'/harvests/{h["id"]}',json={"packing_details":"Changed"}).status_code,409)

    def test_stats_do_not_multiply_across_multiple_harvests(self):
        f=self.farm(); c=self.crop(f["id"]); self.harvest(c["id"]); self.harvest(c["id"])
        result=self.client.get("/farmer/operations").json()
        self.assertEqual(Decimal(result["total_area_acres"]), Decimal("2"))
        self.assertEqual(Decimal(result["planted_area_acres"]), Decimal("1"))
        self.assertEqual(Decimal(result["expected_quantity_kg"]), Decimal("120"))
        self.assertEqual(Decimal(result["actual_harvest_kg"]), Decimal("200"))
        self.assertEqual(self.client.get("/admin/farmer-operations").status_code,403)
        self.actor=3
        self.assertEqual(len(self.client.get("/admin/farmer-operations").json()),2)

    def test_harvest_measurements_and_future_date_validation(self):
        f=self.farm(); c=self.crop(f["id"])
        base=dict(crop_cycle_id=c["id"],harvest_date=str(self.today),total_quantity_kg="10")
        for changes in [{"moisture_percent":"12"}, {"harvest_date":str(self.today+timedelta(days=1))}, {"pack_size_kg":"20"}, {"product_image_url":"javascript:alert(1)"}]:
            response=self.client.post("/harvests",json={**base,**changes})
            self.assertEqual(response.status_code,422,response.text)

    def test_admin_tracks_harvest_to_its_original_crop_and_farmer(self):
        farm = self.farm()
        older_crop = self.crop(farm["id"], "0.50")
        new_crop = self.crop(farm["id"], "0.50")
        new_planting_date = str(self.today - timedelta(days=5))
        self.assertEqual(self.client.patch(f'/crop-cycles/{new_crop["id"]}',
            json={"planting_date": new_planting_date}).status_code, 200)
        older_harvest = self.harvest(older_crop["id"])
        self.actor = 2
        other_farm = self.farm()
        other_crop = self.crop(other_farm["id"])
        other_harvest = self.harvest(other_crop["id"])
        self.actor = 3
        result = self.client.get('/admin/farmer-operations/1')
        self.assertEqual(result.status_code, 200, result.text)
        overview = result.json()
        self.assertEqual(len(overview["harvests"]), 1)
        recorded = overview["harvests"][0]
        self.assertEqual(recorded["id"], older_harvest["id"])
        self.assertNotEqual(recorded["id"], other_harvest["id"])
        self.assertEqual(recorded["crop_cycle_id"], older_crop["id"])
        self.assertEqual(recorded["planting_date"], str(self.planted))
        self.assertEqual(recorded["farm_id"], farm["id"])
        self.assertEqual(recorded["farm_name"], "My Farm")
        self.assertEqual(recorded["variety_name"], "Finger Millet")
        crops = {crop["id"]: crop for crop in overview["crops"]}
        self.assertEqual(crops[new_crop["id"]]["planting_date"], new_planting_date)
        self.assertEqual(crops[older_crop["id"]]["variety_name"], "Finger Millet")
        self.actor = 1
        self.assertEqual(self.client.patch(f'/crop-cycles/{older_crop["id"]}',
            json={"planting_date": new_planting_date}).status_code, 409)
        self.actor = 4
        self.assertEqual(self.client.get('/admin/farmer-operations/1').status_code, 403)

    def test_area_units_are_saved_editable_and_visible_to_admin(self):
        farm = self.post('/farms', dict(name='Unit Farm', district='Jaffna', location='Karainagar',
            area_value='18', area_unit='land_parappu'))
        self.assertEqual(Decimal(farm['area_acres']), Decimal('1'))
        self.assertEqual(Decimal(farm['area_value']), Decimal('18'))
        self.assertEqual(farm['area_unit'], 'land_parappu')
        crop = self.post('/crop-cycles', dict(farm_id=farm['id'], variety_id=1,
            planting_date=str(self.planted), soil_type='Loam', irrigation_method='Drip',
            planted_area_value='24', planted_area_unit='paddy_parappu'))
        self.assertEqual(Decimal(crop['planted_area_acres']), Decimal('1'))
        self.assertEqual(self.client.patch(f'/farms/{farm["id"]}',
            json=dict(area_value='17', area_unit='land_parappu')).status_code, 409)
        result = self.client.patch(f'/farms/{farm["id"]}', json=dict(area_value='36', area_unit='paddy_parappu'))
        self.assertEqual(result.status_code, 200, result.text)
        reread = self.client.get(f'/farms/{farm["id"]}').json()
        self.assertEqual(reread['area_unit'], 'paddy_parappu')
        self.assertEqual(Decimal(reread['area_value']), Decimal('36'))
        self.actor = 3
        overview = self.client.get('/admin/farmer-operations/1').json()
        self.assertEqual(Decimal(overview['total_area_acres']), Decimal('1.5'))
        self.assertEqual(overview['farms'][0]['area_unit'], 'paddy_parappu')
        self.assertEqual(overview['crops'][0]['planted_area_unit'], 'paddy_parappu')
        self.actor = 1
        result = self.client.patch(f'/farms/{farm["id"]}', json={'area_acres':'2.00'})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()['area_unit'], 'acre')
        self.assertEqual(Decimal(result.json()['area_value']), Decimal('2'))

    def test_area_input_rejects_missing_unknown_and_conflicting_units(self):
        common = dict(name='Unit Farm', district='Jaffna', location='Karainagar')
        for fields in [{}, {'area_value':'18'}, {'area_unit':'land_parappu'},
            {'area_value':'0','area_unit':'acre'}, {'area_value':'18','area_unit':'unknown'},
            {'area_acres':'2','area_value':'18','area_unit':'land_parappu'},
            {'area_value':'NaN','area_unit':'acre'}]:
            response = self.client.post('/farms', json={**common, **fields})
            self.assertEqual(response.status_code, 422, response.text)

    def test_repeated_parappu_allocations_use_exact_capacity(self):
        farm = self.post('/farms', dict(name='Unit Farm', district='Jaffna', location='Karainagar',
            area_value='1', area_unit='acre'))
        body = dict(farm_id=farm['id'], variety_id=1, planting_date=str(self.planted),
            soil_type='Loam', irrigation_method='Drip', planted_area_value='1', planted_area_unit='land_parappu')
        for _ in range(18):
            self.post('/crop-cycles', body)
        result = self.client.post('/crop-cycles', json=body)
        self.assertEqual(result.status_code, 409, result.text)
        overview = self.client.get('/farmer/operations').json()
        self.assertEqual(Decimal(overview['planted_area_acres']), Decimal('1'))

    def test_area_stars_are_stored_recalculated_and_admin_visible(self):
        farm = self.post('/farms', dict(name='Rated Farm', district='Jaffna', location='Karainagar',
            area_value='36', area_unit='land_parappu'))
        with self.sessions() as db:
            self.assertEqual(db.get(User, 1).farmer_area_stars, 1)
            self.assertIsNotNone(db.get(User, 1).farmer_area_stars_updated_at)
        self.post('/farms', dict(name='Second Farm', district='Jaffna', location='Karainagar',
            area_value='72', area_unit='paddy_parappu'))
        with self.sessions() as db:
            self.assertEqual(db.get(User, 1).farmer_area_stars, 2)
        result = self.client.patch(f'/farms/{farm["id"]}', json=dict(area_value='1', area_unit='acre'))
        self.assertEqual(result.status_code, 200, result.text)
        with self.sessions() as db:
            self.assertEqual(db.get(User, 1).farmer_area_stars, 1)
        farmer = self.client.get('/farmer/operations').json()
        self.assertEqual(farmer['area_rating']['score'], 1)
        self.assertEqual(Decimal(farmer['total_area_acres']), Decimal('4'))
        self.actor = 3
        rows = {row['farmer_id']: row for row in self.client.get('/admin/farmer-operations').json()}
        self.assertEqual(rows[1]['area_rating']['score'], 1)
        self.assertEqual(rows[2]['area_rating']['score'], 0)
        self.actor = 2
        self.assertEqual(self.client.patch(f'/farms/{farm["id"]}', json={'area_acres':'99'}).status_code, 404)
        self.actor = 1
        self.assertEqual(self.client.patch(f'/farms/{farm["id"]}', json={'farmer_area_stars':5}).status_code, 422)

    def test_area_star_boundaries_and_unit_equivalence(self):
        from fractions import Fraction
        from app.services.farmer_area_rating import stars_for_area
        for area, stars in [('0',0),('.01',1),('2',1),('4',1),('4.00000001',2),
            ('8',2),('8.00000001',3),('12',3),('12.00000001',4),('16',4),('16.00000001',5),('100',5)]:
            self.assertEqual(stars_for_area(Fraction(area)), stars)
        self.assertEqual(stars_for_area(Fraction(36,18)), stars_for_area(Fraction(48,24)))

    def test_booking_fee_then_full_price_callbacks_and_completion(self):
        order,stock_id=self.order()
        self.assertEqual(Decimal(order["booking_fee_amount"]),Decimal("1500"))
        self.assertEqual(Decimal(order["total_payable"]),Decimal("6500"))
        fee=self.payment(order); self.assertEqual(fee["purpose"],"booking_fee")
        checkout=self.checkout(order,fee); self.assertEqual(checkout["fields"]["amount"],"1500.00")
        self.assertEqual(self.callback(checkout,signature="0"*32).status_code,400)
        self.assertEqual(self.callback(checkout,amount="1.00").status_code,400)
        self.assertEqual(self.callback(checkout).status_code,200)
        self.assertEqual(self.callback(checkout).status_code,200)
        self.actor=3
        self.assertEqual(self.client.patch(f'/admin/orders/{order["id"]}/status',json={"status":"completed"}).status_code,409)
        with self.sessions() as db:
            db.get(HarvestStock,stock_id).selling_price_per_kg=Decimal("900"); db.commit()
        self.actor=4
        grain=self.payment(order); self.assertEqual(grain["purpose"],"full_price")
        checkout2=self.checkout(order,grain); self.assertEqual(checkout2["fields"]["amount"],"5000.00")
        self.assertEqual(self.callback(checkout2).status_code,200)
        with self.sessions() as db:
            self.assertFalse(any(p.requires_review for p in db.scalars(select(OrderPayment))))
        self.actor=3
        result=self.client.patch(f'/admin/orders/{order["id"]}/status',json={"status":"completed"})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(self.client.patch(f'/admin/orders/{order["id"]}/status',json={"status":"completed"}).status_code,200)
        with self.sessions() as db:
            stock=db.get(HarvestStock,stock_id)
            self.assertEqual(stock.quantity_on_hand,Decimal("90"));self.assertEqual(stock.reserved_quantity,0)

    def test_legacy_full_payment_and_cancellation_guard(self):
        order,_=self.order("full")
        self.assertEqual(Decimal(order["booking_fee_amount"]),0)
        payment=self.payment(order);checkout=self.checkout(order,payment)
        self.assertEqual(checkout["fields"]["amount"],"5000.00")
        self.assertEqual(self.client.patch(f'/orders/{order["id"]}/cancel').status_code,409)
        self.assertEqual(self.callback(checkout).status_code,200)
        self.actor=3
        result=self.client.patch(f'/admin/orders/{order["id"]}/status',json={"status":"completed"})
        self.assertEqual(result.status_code,200,result.text)

    def test_purchase_history_filters_before_pagination_and_keeps_buyer_ownership(self):
        booking, stock_id = self.order()
        def create(plan):
            return self.post('/orders', dict(request_key=str(uuid4()), payment_plan=plan,
                recipient_name='Buyer Name', phone='0771234567', delivery_address='Jaffna delivery address',
                items=[dict(stock_id=stock_id, quantity_kg='5.00', expected_unit_price='500.00')]))
        online = create('full')
        second_booking = create('booking_plus_full')
        second_online = create('full')
        with self.sessions() as db:
            db.add(User(id=6, name='Other buyer', phone='0700000006', password_hash='unused', role='buyer', is_active=True))
            db.commit()
        self.actor = 6
        other = create('booking_plus_full')
        self.actor = 4
        for plan, expected in [('booking_plus_full', [second_booking['id'], booking['id']]),
                               ('full', [second_online['id'], online['id']])]:
            response = self.client.get('/orders', params={'payment_plan':plan})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual([row['id'] for row in response.json()], expected)
            page = self.client.get('/orders', params={'payment_plan':plan, 'offset':1, 'limit':1})
            self.assertEqual([row['id'] for row in page.json()], expected[1:])
        all_orders = self.client.get('/orders').json()
        self.assertEqual(len(all_orders), 4)
        self.assertNotIn(other['id'], [row['id'] for row in all_orders])
        self.assertEqual(self.client.get('/orders', params={'payment_plan':'invalid'}).status_code, 422)

    def test_online_order_has_no_booking_fee_and_cannot_reuse_key_as_booking(self):
        online, stock_id = self.order('full')
        self.assertEqual(Decimal(online['booking_fee_amount']), Decimal('0'))
        self.assertEqual(Decimal(online['total_payable']), Decimal('5000'))
        with self.sessions() as db:
            stored = db.get(Order, online['id'])
            request_key = str(stored.request_key)
            reserved = db.get(HarvestStock, stock_id).reserved_quantity
        conflict = self.client.post('/orders', json=dict(request_key=request_key,
            payment_plan='booking_plus_full', recipient_name='Buyer Name', phone='0771234567',
            delivery_address='Jaffna delivery address', items=[dict(stock_id=stock_id,
                quantity_kg='10.00', expected_unit_price='500.00')]))
        self.assertEqual(conflict.status_code, 409, conflict.text)
        with self.sessions() as db:
            self.assertEqual(db.get(HarvestStock, stock_id).reserved_quantity, reserved)
            self.assertEqual(len(list(db.scalars(select(Order)))), 1)

    def test_schedule_validation_and_unknown_schedule(self):
        self.actor=3
        self.assertEqual(self.client.patch('/crop-varieties/1',json={"growth_schedule":[{"start_day":10,"label":"Example"}]}).status_code,422)
        self.assertEqual(self.client.patch('/crop-varieties/1',json={"growth_schedule":None}).status_code,200)
        self.actor=1;f=self.farm();c=self.crop(f["id"])
        self.assertEqual(c["growth_stage"],"Stage schedule not configured")

    def test_order_ownership_and_immutable_pack_snapshot(self):
        order,_=self.order()
        self.assertEqual(order["items"][0]["packing_details"],"Sealed food-grade bag")
        self.assertEqual(self.client.get(f'/orders/{order["id"]}').status_code,200)
        self.actor=1
        self.assertEqual(self.client.get(f'/orders/{order["id"]}').status_code,403)

    def test_ai_output_gate_rejects_other_crop_and_malformed_output(self):
        from app.routers.crop_care_ai import generate_crop_advice
        from fastapi import HTTPException
        response=MagicMock();response.choices[0].finish_reason="stop"
        for answer, expected in [('{"scope":"other_crop","answer":"Do something to tomato"}',"சரியான"), ('not json',None)]:
            response.choices[0].message.content=answer
            with patch('app.routers.crop_care_ai.Groq') as groq:
                groq.return_value.__enter__.return_value.chat.completions.create.return_value=response
                if expected is None:
                    with self.assertRaises(HTTPException):generate_crop_advice({},"question",{"GROQ_API_KEY":"fake", "AI_MODEL":"fake"})
                else:
                    result=generate_crop_advice({},"question",{"GROQ_API_KEY":"fake", "AI_MODEL":"fake"})
                    self.assertNotIn("tomato",result)

    def test_payment_keys_are_idempotent_and_late_failure_does_not_undo_success(self):
        order,_=self.order()
        key=str(uuid4())
        first=self.post(f'/orders/{order["id"]}/payments', {"request_key":key},200)
        again=self.post(f'/orders/{order["id"]}/payments', {"request_key":key},200)
        self.assertEqual(first["id"],again["id"])
        checkout=self.checkout(order,first);self.callback(checkout)
        again=self.post(f'/orders/{order["id"]}/payments', {"request_key":key},200)
        self.assertEqual(again["purpose"],"booking_fee")
        self.assertEqual(again["status"],"paid")
        self.assertEqual(self.client.get(f'/orders/{order["id"]}').json()["payment_state"],"booking_confirmed")
        self.callback(checkout,code="-2")
        self.assertEqual(self.client.get(f'/orders/{order["id"]}').json()["payment_state"],"booking_confirmed")

    def test_chargeback_blocks_full_price_checkout(self):
        order,_=self.order();fee=self.payment(order);checkout=self.checkout(order,fee)
        self.callback(checkout);self.callback(checkout,code="-3")
        result=self.client.post(f'/orders/{order["id"]}/payments',json={"request_key":str(uuid4())})
        self.assertEqual(result.status_code,409,result.text)
        self.assertEqual(self.client.get(f'/orders/{order["id"]}').json()["payment_state"],"requires_review")

    def test_public_metadata_and_whole_pack_enforcement(self):
        order,stock_id=self.order()
        result=self.client.get(f'/public/stocks/{stock_id}')
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(result.json()["packing_details"],"Sealed food-grade bag")
        invalid=dict(request_key=str(uuid4()),payment_plan="booking_plus_full",recipient_name="Buyer Name",phone="0771234567",
            delivery_address="Jaffna delivery address",items=[dict(stock_id=stock_id,quantity_kg="3.00",expected_unit_price="500.00")])
        self.assertEqual(self.client.post('/orders',json=invalid).status_code,409)

    def test_photo_upload_is_owned_pending_only(self):
        from app.image_service import UploadedImage
        f=self.farm();c=self.crop(f["id"]);h=self.harvest(c["id"])
        self.actor=2
        self.assertEqual(self.client.put(f'/harvests/{h["id"]}/images/product',files={"file":("x.png",b"fake","image/png")}).status_code,404)
        self.actor=1
        with patch('app.routers.harvests.upload_crop_image',return_value=UploadedImage(url="https://example.com/millet.png",public_id="own-photo")):
            result=self.client.put(f'/harvests/{h["id"]}/images/product',files={"file":("x.png",b"fake","image/png")})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(result.json()["product_image_url"],"https://example.com/millet.png")

if __name__ == '__main__':
    unittest.main()
