def signup_and_login(client, name, email, phone):
    signup = client.post("/api/auth/signup", json={"full_name": name, "email": email, "phone": phone})
    if signup.status_code == 409:
        login = client.post("/api/auth/login", json={"email": email})
        assert login.status_code == 200, login.text
    verified = client.post("/api/auth/verify", json={"email": email, "code": "123456"})
    assert verified.status_code == 200, verified.text
    return {"Authorization": f"Bearer {verified.json()['token']}"}
