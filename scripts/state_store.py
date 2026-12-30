"""Course-scoped persistence. A committed journal can be replayed after interruption."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .course_paths import safe_component, course_key
else:
    from course_paths import safe_component, course_key

VERSION = '5.3.0'
SCHEMA = 'teacher.skill/state/v2'


def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def digest(data):
    if not isinstance(data, bytes):
        data = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(data).hexdigest()


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r'[\w-][\w.-]{0,119}', value) or value.endswith('.'):
        raise ValueError('标识无效 %r' % value)
    if safe_component(value.split('.')[0]) != value.split('.')[0]:
        raise ValueError('标识不可用于文件名')
    return value


def read(path):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except (UnicodeError, ValueError) as e:
        raise ValueError('JSON 损坏，已保留原件 %s' % path) from e


def atomic(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, bytes):
        content = content.encode('utf-8')
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.teacher-')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def lock(folder):
    """OS lock, automatically released on process exit, including abnormal exit."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / '.teacher.lock').open('a+b') as f:
        if os.name == 'nt':
            import msvcrt
            if not f.seek(0, 2):
                f.write(b'0')
                f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == 'nt':
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)


def default_state(name='default'):
    stamp = now()
    return {
        'meta': dict(name=name, version=VERSION, created_at=stamp, updated_at=stamp),
        'user': dict(level=None, familiar_fields=[], learning_goal='', time_expectation='', preference=''),
        'route': dict(subject=name, material_type='', total_units=0, units=[]),
        'progress': dict(status='new', current_unit_index=0, completed_units=[], overall_percent=0),
        'verification': dict(checkpoints=[], final_result=None),
        'review': dict(last_check_at=None, due_count=0, overdue=[]),
        'mastery': dict(version=VERSION, concepts={}, next_action=None, updated_at=stamp),
        'revision': 0,
    }


def normalize_state(state):
    if not isinstance(state, dict) or not isinstance(state.get('meta', {}), dict):
        raise ValueError('状态格式无效')
    for k, v in default_state(state.get('meta', {}).get('name', 'default')).items():
        actual = state.setdefault(k, v)
        if type(actual) is not type(v):
            raise ValueError('状态字段类型错误 ' + k)
        if isinstance(v, dict):
            for field, default in v.items():
                val = actual.setdefault(field, default)
                if isinstance(default, (list, dict)) and type(val) is not type(default):
                    raise ValueError('状态字段格式错误 ' + field)
    if state['revision'] < 0:
        raise ValueError('状态修订号错误')
    state['meta']['version'] = state['mastery']['version'] = VERSION
    return state


def load_state(path):
    return normalize_state(read(path))


def save_state(path, state, *, create=False):
    """Compatibility CLI writes use compare-and-swap. Never overwrite a managed ledger."""
    path = Path(path)
    with lock(path.parent):
        if create and path.exists():
            raise FileExistsError(str(path))
        prior = read(path) if path.exists() else {}
        if prior.get('schema') == SCHEMA or state.get('schema') == SCHEMA:
            raise ValueError('此课程已启用分问记录，请用 teacher.py 更新，避免绕过原始凭据')
        if prior.get('revision', 0) != state.get('revision', 0):
            raise ValueError('学习记录已更新，请重新加载')
        normalize_state(state)
        state['meta']['updated_at'] = state['mastery']['updated_at'] = now()
        state['revision'] += 1
        atomic(path, dumps(state))


class Course:
    def __init__(self, root, name):
        self.root = Path(root).expanduser().resolve(strict=True)
        self.name = safe_component(name, fallback='')
        if not self.root.is_dir() or not self.name or self.name != name:
            raise ValueError('请使用有效的工作区和课程目录名')
        self.public = self.root / '讲义' / self.name
        self.private = self.root / 'teachers' / self.name
        self.state = self.private / 'learning-state.json'
        self.pending = self.private / '.commit.json'
        self.workspace_id = 'ws-' + course_key(self.root)[:20]
        for path in (self.public, self.private, self.state, self.pending, self.public / 'answers'):
            self.check(path)

    def check(self, path):
        if path.resolve() != path or not any(path.is_relative_to(d) for d in (self.public, self.private)):
            raise ValueError('课程路径冲突或含目录链接 %s' % path)
        return path

    def get(self):
        if self.pending.exists():
            raise ValueError('上次提交未结束，请运行 recover')
        state = load_state(self.state)
        if state.get('schema') != SCHEMA:
            raise ValueError('请先运行 migrate 预演')
        if state.get('workspace_id') != self.workspace_id or state['meta']['name'] != self.name:
            raise ValueError('课程所属目录不匹配，请回到原工作区')
        for field in ('sheets', 'artifacts', 'grades', 'requirements', 'materials'):
            if not isinstance(state.get(field), dict):
                raise ValueError('缺少课程数据 ' + field)
        if __package__:
            from .planning import reconcile
        else:
            from planning import reconcile
        reconcile(state)
        return state

    @contextmanager
    def writing(self):
        with lock(self.private):
            self.recover()
            yield

    def recover(self):
        if self.pending.exists():
            jobs = read(self.pending)
            for relative, payload in jobs.items():
                target = self.check(self.root / relative)
                if target == self.pending or not isinstance(payload, str):
                    raise ValueError('提交清单无效')
                atomic(target, payload)
            self.pending.unlink()

    def commit(self, files, state=None):
        """Hold writing() throughout. Immutable records and index precede the state pointer."""
        if state is not None:
            normalize_state(state)
            state['revision'] += 1
            state['meta']['updated_at'] = state['mastery']['updated_at'] = now()
            files[self.state] = dumps(state)
        for path in files:
            self.check(path)
            if path.exists() and not path.is_file():
                raise ValueError('目标文件与目录冲突 %s' % path)
            path.parent.mkdir(parents=True, exist_ok=True)
        jobs = {str(p.relative_to(self.root)): body for p, body in files.items()}
        atomic(self.pending, dumps(jobs))
        self.recover()
