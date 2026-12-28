"""Optional host adapter. The embedding plugin must authenticate and authorize each request.

Construct with a trusted Course and opaque session key from the host, never from posted JSON.
notify(event) should return True on acknowledgement and deduplicate by event_id.
"""
from __future__ import annotations

if __package__:
    from . import assessment
    from .state_store import digest, ident, read, dumps
else:
    import assessment
    from state_store import digest, ident, read, dumps


class Bridge:
    def __init__(self, course, session, notify=None, ask=None):
        if not session:
            raise ValueError('需要已授权的会话')
        self.course = course
        self.owner = digest([course.workspace_id, session])
        self.notify = notify
        self.ask = ask

    def capabilities(self):
        caps = ['answers-v2','results']
        if self.notify:
            caps.append('events')
        if self.ask:
            caps.append('questions')
        return caps

    def dispatch(self, endpoint, body):
        c = self.course
        state = c.get()
        if any(body.get(k) != state[k] for k in ('workspace_id','course_id')):
            raise ValueError('课程不匹配')
        if endpoint == 'questions' and self.ask:
            text = body.get('text')
            if not isinstance(text,str) or not 0<len(text.strip())<=4000:
                raise ValueError('请检查问题长度')
            sheet = assessment.sheet_for(c,state,body)
            answer = self.ask(dict(lesson_id=sheet['lesson_id'], sheet=assessment.key_for(sheet),
                                   step=str(body.get('step',''))[:120], text=text))
            return {'ok':True, 'answer':str(answer)[:8000]}
        sid = ident(body.get('submission_id'))
        if endpoint == 'results':
            if assessment.receipt(c,sid).get('owner') != self.owner:
                raise ValueError('此回执不属于当前会话')
            return dict(assessment.feedback(c,body),ok=True)
        if endpoint != 'answers':
            raise ValueError('未知接口')
        result = assessment.receive(c,body,owner=self.owner)
        sid = result['submission_id']
        ack = c.private/'notifications'/(sid+'.json')
        notified = ack.exists()
        if self.notify and not notified:
            event = dict(event_id='submitted-'+sid,submission_id=sid,
                         course_id=state['course_id'],kind='submitted')
            try:
                notified = self.notify(event) is True
            except (OSError,TimeoutError):
                notified = False
            if notified:
                with c.writing():
                    c.commit({ack:dumps(event)})
        return dict(result,ok=True,notified=notified)
