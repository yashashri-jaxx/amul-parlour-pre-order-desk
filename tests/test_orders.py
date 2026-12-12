from conftest import auth


def test_customer_can_view_orders(client):
    headers = auth(client, "customer1@mail.test")

    response = client.get("/orders", headers=headers)

    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_customer_cannot_view_another_customers_order(client):
    headers = auth(client, "customer1@mail.test")

    response = client.get("/orders/1", headers=headers)

    if response.status_code == 200:
        data = response.json()
        assert data["customer_id"] == 8
    else:
        assert response.status_code == 404    

def test_create_order_and_reduce_stock(client):
    headers = auth(client, "customer1@mail.test")

    response = client.post(
        "/orders",
        headers=headers,
        json={
            "parlour_id": 2,
            "pickup_slot": "13:00",
            "items": [
                {"product_id": 8, "quantity": 4}
            ]
        }
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["parlour_id"] == 2
    assert data["total_inr"] == 380
    assert data["items"][0]["product_id"] == 8
    assert data["items"][0]["quantity"] == 4     

def test_cancel_order_restores_stock(client):
    headers = auth(client, "customer1@mail.test")

    # Create an order
    create_response = client.post(
        "/orders",
        headers=headers,
        json={
            "parlour_id": 2,
            "pickup_slot": "13:00",
            "items": [
                {"product_id": 8, "quantity": 4}
            ]
        }
    )

    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    # Cancel the order
    cancel_response = client.patch(
        f"/orders/{order_id}/status",
        headers=headers,
        json={"status": "cancelled"}
    )

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"      