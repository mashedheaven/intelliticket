import pytest

def test_health_check(client):
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_root_endpoint(client):
    """Test the root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()

@pytest.mark.parametrize("path", ["incidents", "comments", "knowledge", "categories", "users", "issue-resolutions", "employees"])
def test_every_list_works_on_a_new_database(client, path):
    """The backend creates the tables it needs when it starts."""
    response = client.get(f"/{path}/")
    assert response.status_code == 200
    assert response.json() == []

@pytest.mark.parametrize("path", ["incidents", "comments", "knowledge", "users", "issue-resolutions", "employees"])
def test_pages_cannot_be_negative(client, path):
    assert client.get(f"/{path}/?skip=-1").status_code == 422
    assert client.get(f"/{path}/?limit=-1").status_code == 422

def test_database_not_answering(client):
    """Without a database nothing works, so the health check has to say so."""
    from sqlalchemy import create_engine
    from app import database

    database.SessionLocal.configure(bind=create_engine("postgresql://nobody@127.0.0.1:1/nothing"))
    try:
        for path in ("/health", "/incidents/"):
            response = client.get(path)
            assert response.status_code == 503
            assert response.json() == {"detail": "The database isn't answering"}
    finally:
        database.SessionLocal.configure(bind=database.engine)

def test_values_the_database_refuses(client):
    """The message says what is wrong, but doesn't show the SQL and the values in it."""
    user = client.post("/users/", json={"name": "Rita", "email": "rita@example.com", "role": "User"}).json()
    response = client.put(f"/users/{user['id']}", json={"name": None})
    assert response.status_code == 400
    assert response.json()["detail"].startswith("The database refused this: null value in column")
    assert "UPDATE" not in response.text and "rita@example.com" not in response.text
