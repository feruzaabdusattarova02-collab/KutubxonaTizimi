 
import pytest
from app import app, db


@pytest.fixture
def client():
    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite://"
    )

    with app.app_context():
        db.drop_all()
        db.create_all()

        with app.test_client() as test_client:
            yield test_client

        db.session.remove()
        db.drop_all()


def test_bosh_sahifa(client):
    response = client.get("/")
    assert response.status_code == 200


def test_kitob_qoshish(client):
    response = client.post(
        "/book/add",
        data={
            "title": "Test kitobi",
            "author": "Test muallif",
            "category": "Roman",
            "quantity": "5"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Test kitobi" in response.get_data(as_text=True)


def test_oquvchi_qoshish(client):
    response = client.post(
        "/reader/add",
        data={
            "full_name": "Test Oquvchi",
            "phone": "901112233"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Test Oquvchi" in response.get_data(as_text=True)
