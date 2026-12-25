import pytest

def test_comments(client):
    number = client.post("/incidents/", json={"state": "New"}).json()["number"]
    for text in ("First", "Second"):
        comment = {"ticket_id": number, "author": "Rita", "comment": text, "type": "Additional comment"}
        assert client.post("/comments/", json=comment).status_code == 200
    comments = client.get(f"/comments/?ticket_id={number}").json()
    assert [comment["comment"] for comment in comments] == ["Second", "First"]  # newest first
    assert client.post("/comments/", json={**comment, "ticket_id": "INC9999999"}).status_code == 404

@pytest.mark.parametrize("path", [
    "/knowledge/?tag=vpn", "/knowledge/?search=reconnect", "/knowledge/search?query=vpn", "/knowledge/search/?query=vpn"
])
def test_find_knowledge_articles(client, path):
    client.post("/knowledge/", json={"title": "Fix the VPN", "content": "Reconnect it.", "tags": ["vpn", "network"]})
    client.post("/knowledge/", json={"title": "Add a printer", "content": "Plug it in.", "tags": ["printer"]})
    assert [article["title"] for article in client.get(path).json()] == ["Fix the VPN"]

def test_category_with_a_slash_in_its_name(client):
    path = "/categories/Server Disk/Memory Utilization Alerts"
    client.post("/categories/", json={"issue_category": "Server Disk/Memory Utilization Alerts"})
    assert client.put(path, json={"support_group": "Servers"}).json()["support_group"] == "Servers"
    assert client.get(path).status_code == 200
    assert client.delete(path).status_code == 200
    assert client.get(path).status_code == 404

def test_users_need_their_own_email_address(client):
    rita = {"name": "Rita", "email": "rita@example.com", "role": "User"}
    assert client.post("/users/", json=rita).status_code == 200
    assert client.post("/users/", json=rita).status_code == 400
    assert [user["name"] for user in client.get("/users/?search=rit").json()] == ["Rita"]
