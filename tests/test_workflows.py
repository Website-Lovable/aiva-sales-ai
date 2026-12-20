from app.agents_team import classify


def test_classify_routes_b2b_keywords():
    assert classify('Chúng tôi là một doanh nghiệp muốn đào tạo in-house cho công ty') == 'AI-02'


def test_classify_routes_b2c_keywords():
    assert classify('Em là học viên cá nhân muốn tìm khóa học AI') == 'AI-03'


def test_classify_default_assumption_is_b2b():
    # Brief mơ hồ, không khớp từ khóa nào — mặc định AI-02, cần xác nhận lại (ghi trong HANDOFF).
    assert classify('Chào anh, cho em hỏi về AI với ạ') == 'AI-02'


def test_requires_auth(client):
    assert client.get('/api/tasks').status_code == 401


def test_health(client):
    assert client.get('/health').json() == {'status': 'ok'}


def test_mock_task_lifecycle_routes_to_b2b(admin):
    r = admin.post('/api/tasks', json={
        'title': 'Khách hỏi đào tạo AI cho doanh nghiệp',
        'brief': 'Công ty chúng tôi là một doanh nghiệp 50 nhân sự, muốn đào tạo in-house về AI',
    })
    assert r.status_code == 201
    task_id = r.json()['id']
    detail = admin.get(f'/api/tasks/{task_id}').json()
    assert detail['status'] == 'awaiting_approval'
    assert len(detail['children']) == 1
    assert detail['children'][0]['owner'] == 'AI-02'
    assert detail['children'][0]['status'] == 'awaiting_approval'
    assert 'GIẢ LẬP' in detail['result']


def test_mock_task_lifecycle_routes_to_b2c(admin):
    r = admin.post('/api/tasks', json={
        'title': 'Học viên cá nhân hỏi khóa học',
        'brief': 'Em là học viên cá nhân, muốn tìm khóa học AI cho người mới bắt đầu',
    })
    task_id = r.json()['id']
    detail = admin.get(f'/api/tasks/{task_id}').json()
    assert detail['children'][0]['owner'] == 'AI-03'


def test_approve_decision(admin):
    r = admin.post('/api/tasks', json={'title': 'Khách hỏi chung', 'brief': 'Công ty tôi là doanh nghiệp cần tư vấn'})
    task_id = r.json()['id']
    decision = admin.post(f'/api/tasks/{task_id}/decision', json={'action': 'approve'})
    assert decision.status_code == 200
    assert decision.json()['status'] == 'approved'


def test_csrf_required_for_mutations(client):
    r = client.post('/api/login', json={'username': 'admin', 'password': 'test-password-123'})
    assert r.status_code == 200
    # Cố tình KHÔNG gắn x-csrf-token để kiểm tra bị chặn.
    r2 = client.post('/api/tasks', json={'title': 'x', 'brief': 'y' * 10})
    assert r2.status_code == 403
