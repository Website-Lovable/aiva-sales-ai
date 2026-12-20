"""Real SDK Runner + local tools, scripted Model. ZERO OpenAI/network calls."""
import asyncio
import json
import pytest
import uuid
from agents import Model, ModelResponse, Usage
from openai.types.responses import ResponseOutputMessage, ResponseOutputText, ResponseFunctionToolCall
from app.agents_team import Team, LimitExceeded
from app.config import Settings
from app.db import database, Task


def message(text):
    return ResponseOutputMessage(id='test-message', type='message', role='assistant', status='completed',
                                  content=[ResponseOutputText(type='output_text', text=text, annotations=[])])


def call(name, args):
    return ResponseFunctionToolCall(type='function_call', name=name, call_id='test-' + uuid.uuid4().hex, arguments=json.dumps(args))


class ScriptedModel(Model):
    def __init__(self, loop=False, specialist='AI-02'):
        self.seen = []
        self.loop = loop
        self.specialist = specialist

    async def get_response(self, system_instructions, input, model_settings, tools, output_schema, handoffs, tracing, **kwargs):
        names = [getattr(t, 'name', '') for t in tools]
        if 'delegate' in names:
            role = 'AI-01'
        elif 'B2B' in (system_instructions or ''):
            role = 'AI-02'
        else:
            role = 'AI-03'
        self.seen.append(role)
        items = input if isinstance(input, list) else []
        outputs = [x for x in items if isinstance(x, dict) and x.get('type') == 'function_call_output']
        if role == 'AI-01' and (not outputs or self.loop):
            result = [call('delegate', {'specialist': self.specialist, 'brief': 'Yêu cầu kiểm thử SDK; dữ liệu mẫu, không có dữ liệu kinh doanh thật'})]
        elif role in ('AI-02', 'AI-03') and not outputs:
            result = [call('lead_qualify_checklist', {})]
        else:
            text = 'KIỂM THỬ SDK — mô hình có kịch bản. ' + json.dumps(outputs, ensure_ascii=False)
            result = [message(text)]
        return ModelResponse(output=result, usage=Usage(requests=1, input_tokens=20, output_tokens=30, total_tokens=50), response_id='scripted')

    async def stream_response(self, *args, **kwargs):
        raise NotImplementedError('No streaming in tests')
        yield


def make_team(tmp_path, owner='AI-01', model=None, budget=20, **kwargs):
    cfg = Settings(database_url='sqlite:///' + str(tmp_path / 'sdk.db'), mode='live', **kwargs)
    engine, sessions = database(cfg.database_url)
    with sessions() as db:
        task = Task(owner=owner, title='SDK integration fixture', brief='Kiểm tra tích hợp SDK, không gọi OpenAI',
                    mode='live', consent=1, budget=budget)
        db.add(task)
        db.commit()
        task_id = task.id
    return Team(cfg, sessions, task_id, model_override=model or ScriptedModel()), engine


@pytest.mark.parametrize('role,specialist', [('AI-02', 'AI-02'), ('AI-03', 'AI-03')])
def test_independent_sdk_specialists(tmp_path, role, specialist):
    team, engine = make_team(tmp_path, owner=role)
    asyncio.run(team.execute())
    with team.sessions() as db:
        task = db.get(Task, team.id)
        assert task.status == 'awaiting_approval'
        assert team.ledger.calls >= 1
        assert set(team.model_override.seen) == {role}
    engine.dispose()


def test_sdk_director_delegates_and_persists_child(tmp_path):
    team, engine = make_team(tmp_path, model=ScriptedModel(specialist='AI-02'))
    asyncio.run(team.execute())
    with team.sessions() as db:
        assert db.get(Task, team.id).status == 'awaiting_approval'
        from sqlalchemy import select
        children = db.scalars(select(Task).where(Task.parent_id == team.id)).all()
        assert len(children) == 1
        assert children[0].owner == 'AI-02'
        assert children[0].status == 'awaiting_approval'
        assert json.loads(children[0].usage)['calls'] >= 1
    assert team.ledger.delegations == 1
    assert set(team.model_override.seen) == {'AI-01', 'AI-02'}
    assert team.ledger.calls <= team.s.max_calls
    engine.dispose()


def test_budget_blocks_before_model(tmp_path):
    team, engine = make_team(tmp_path, budget=.000001)
    asyncio.run(team.execute())
    assert team.model_override.seen == []
    with team.sessions() as db:
        assert db.get(Task, team.id).status == 'failed'
    engine.dispose()


def test_delegation_loop_is_bounded(tmp_path):
    team, engine = make_team(tmp_path, model=ScriptedModel(loop=True))
    asyncio.run(team.execute())
    with team.sessions() as db:
        assert db.get(Task, team.id).status == 'failed'
    assert team.ledger.delegations <= team.s.max_delegations
    engine.dispose()


def test_specialists_cannot_delegate(tmp_path):
    team, engine = make_team(tmp_path)
    for role in ('AI-02', 'AI-03'):
        agent = team.build_agent(role)
        assert 'delegate' not in [getattr(t, 'name', '') for t in agent.tools]
    engine.dispose()


def test_delegate_rejects_invalid_target(tmp_path):
    team, engine = make_team(tmp_path)
    with pytest.raises(LimitExceeded):
        asyncio.run(team.delegate('AI-01', 'brief bất kỳ'))
    engine.dispose()
