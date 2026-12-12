

from conftest import auth


def test_create_complaint(client):
    headers = auth(client, "customer1@mail.test")

    response = client.post(
        "/complaints",
        headers=headers,
        json={
            "parlour_id": 1,
            "text": "The bill has an incorrect charge."
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["category"] == "billing"
    assert data["priority"] == "P2"
    assert data["customer_id"] == 8


def test_customer_cannot_get_complaints(client):
    headers = auth(client, "customer1@mail.test")

    response = client.get("/complaints", headers=headers)

    assert response.status_code == 403


def test_customer_cannot_search_similar_complaints(client):
    headers = auth(client, "customer1@mail.test")

    response = client.get(
        "/complaints/similar",
        params={"q": "The bill has an incorrect charge"},
        headers=headers
    )

    assert response.status_code == 403


def test_complaints_without_token(client):
    response = client.get("/complaints")

    assert response.status_code == 401


def test_similar_without_token(client):
    response = client.get(
        "/complaints/similar",
        params={"q": "The bill has an incorrect charge"}
    )

    assert response.status_code == 401
