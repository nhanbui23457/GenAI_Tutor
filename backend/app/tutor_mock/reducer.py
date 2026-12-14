"""Pure transitions. IDs and delivery evidence come from the backend, never Gemini."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from uuid import UUID

from .domain import (FixturePolicy, LearningState, QuestionState, TutorError, answer_digests,
                     grade, instant_hints, reveal_eligible, validate_plan)
from .schemas import (MODE_ACTIONS, EventSummary, FreeChatView, InstantCheck, LastAttempt,
                      LessonView, Navigation, PracticeView, QuestionStatus, Scope, Summary,
                      TutorRequest, TutorStateView)


def allowed_actions(state: LearningState, policy: FixturePolicy) -> list[str]:
    if state.session_status != 'active':
        return []
    if state.mode == 'free_chat':
        return ['chat', 'set_context']
    if state.mode == 'lesson':
        actions = ['explain_concept', 'give_example', 'recap', 'ready_for_practice']
        if state.hint_level < 3:
            actions.append(['observe', 'reflect', 'deepen'][state.hint_level])
        if state.last_hint_message_id:
            actions.append('rephrase')
        return actions
    if state.current_index is None:
        return ['practice_start']
    q = state.questions[state.current_index]
    # Em được chuyển sang câu khác (go_to) và nộp bài (finish_practice) bất cứ lúc nào,
    # kể cả khi câu đang làm chưa xong.
    if q.phase.startswith('resolved_'):
        return (['next'] if state.current_index < 7 else []) + ['go_to', 'finish_practice']
    actions = ['submit_answer'] if q.phase == 'awaiting_answer' else ['retry_answer']
    if q.hint_level < 3:
        actions.append('request_hint')
    if q.last_hint_message_id:
        actions.append('rephrase')
    if reveal_eligible(q, policy):
        actions.append('reveal_answer')
    return actions + ['go_to', 'finish_practice']


def _question_status(q: QuestionState) -> str:
    if q.phase == 'resolved_correct':
        return 'correct'
    if q.phase == 'resolved_revealed':
        return 'revealed'
    return 'in_progress' if q.attempts or q.hint_level else 'not_started'


def public_state(state: LearningState, policy: FixturePolicy,
                 pending: EventSummary | None = None) -> TutorStateView:
    if state.mode == 'lesson':
        view = LessonView(step=state.step, hint_level=state.hint_level,
                          last_hint_message_id=state.last_hint_message_id,
                          navigation_intent=Navigation(lesson_id=state.context.lesson_id)
                          if state.step == 'ready_for_practice' else None)
    elif state.mode == 'free_chat':
        view = FreeChatView(context_revision=state.context_revision,
                            last_context_message_id=state.last_context_message_id)
    else:
        index = state.current_index
        q = state.questions[index] if index is not None else QuestionState()
        summary = Summary(
            correct_eventually_count=sum(x.phase == 'resolved_correct' for x in state.questions),
            correct_first_attempt_count=sum(bool(x.attempts and x.attempts[0].is_correct) for x in state.questions),
            revealed_count=sum(x.phase == 'resolved_revealed' for x in state.questions),
            total_attempts=sum(len(x.attempts) for x in state.questions))
        count = summary.correct_eventually_count + summary.revealed_count
        finished = count == 8 or (index is not None and state.session_status == 'completed')
        current = state.plan[index] if index is not None else None
        view = PracticeView(
            phase='completed' if finished else ('not_started' if index is None else 'in_progress'),
            current_sequence_no=index + 1 if index is not None else None,
            current_session_exercise_id=state.plan[index].public.session_exercise_id if index is not None else None,
            question_phase=q.phase if index is not None else None,
            current_question=deepcopy(state.plan[index].public) if index is not None else None,
            attempt_no=len(q.attempts), last_attempt=deepcopy(q.attempts[-1]) if q.attempts else None,
            hint_level=q.hint_level, can_explain_solution=q.can_explain_solution,
            show_answer=q.show_answer, reveal_eligible=reveal_eligible(q, policy),
            permissions_reason=q.permissions_reason, last_hint_message_id=q.last_hint_message_id,
            solution_display=deepcopy(state.plan[index].solution) if index is not None and q.show_answer and q.can_explain_solution else None,
            completed_count=count, practice_completion=count == 8, summary=summary,
            questions=[QuestionStatus(session_exercise_id=e.public.session_exercise_id, sequence_no=i + 1,
                                      status=_question_status(x))
                       for i, (e, x) in enumerate(zip(state.plan, state.questions))],
            instant_check=InstantCheck(answer_digests=answer_digests(current), hints=instant_hints(current))
            if current is not None and state.session_status == 'active' else None)
    return TutorStateView(session_id=state.session_id, mode=state.mode, state_version=state.version,
        session_status=state.session_status, context=state.context,
        context_ready=state.context.grade_level is not None,
        can_send=state.session_status == 'active' and pending is None, pending_event=pending,
        allowed_actions=allowed_actions(state, policy) if pending is None else [], learning=view)


@dataclass(frozen=True)
class Effect:
    state: LearningState
    applied: bool
    is_correct: bool | None = None
    target_hint: int | None = None


def reduce(state: LearningState, request: TutorRequest, policy: FixturePolicy, *,
           message_id: UUID, attempt_id: UUID, delivered: bool = False) -> Effect:
    """No I/O, clocks or ID generation. A delivery flag is backend-confirmed evidence."""
    try:
        request.validate_mode_fields(state.mode)
    except ValueError as exc:
        raise TutorError(str(exc), 422) from exc
    action = request.action
    if action not in MODE_ACTIONS[state.mode]:
        raise TutorError('action_wrong_mode')
    if state.session_status != 'active':
        raise TutorError('session_closed')
    if action not in allowed_actions(state, policy):
        raise TutorError('action_invalid_phase')
    if state.mode != 'practice' and request.session_exercise_id is not None:
        raise TutorError('unexpected_assignment', 422)
    target_index = None
    if state.mode == 'practice' and action == 'go_to':
        ids = [e.public.session_exercise_id for e in state.plan]
        if request.session_exercise_id not in ids:
            raise TutorError('assignment_not_found', 404)
        target_index = ids.index(request.session_exercise_id)
        if target_index == state.current_index:
            raise TutorError('assignment_already_current')
    elif state.mode == 'practice' and action not in {'practice_start', 'finish_practice'}:
        if request.session_exercise_id != state.plan[state.current_index].public.session_exercise_id:
            raise TutorError('assignment_not_current')
    new = deepcopy(state)
    if state.mode == 'free_chat':
        if action == 'set_context':
            context = request.context
            if state.context.lesson_id and (context.grade_level != state.context.grade_level or context.series_code != state.context.series_code):
                raise TutorError('context_conflicts_with_lesson')
            new.context = Scope(grade_level=context.grade_level, series_code=context.series_code,
                                lesson_id=state.context.lesson_id, lesson_code=context.lesson_code)
            new.context_revision += 1
            new.last_context_message_id = message_id
        return Effect(new, action == 'set_context')
    if state.mode == 'lesson':
        level = {'observe': 1, 'reflect': 2, 'deepen': 3}.get(action)
        if action == 'rephrase' and request.source_message_id != state.last_hint_message_id:
            raise TutorError('hint_source_not_current')
        if delivered or action == 'ready_for_practice':
            new.step = action if action != 'rephrase' else state.step
            if level or action == 'rephrase':
                new.hint_level = level or state.hint_level
                new.last_hint_message_id = message_id
        return Effect(new, delivered or action == 'ready_for_practice', target_hint=level)
    if action == 'practice_start':
        validate_plan(state)
        new.questions = [QuestionState() for _ in state.plan]
        new.current_index = 0
        return Effect(new, True)
    q = new.questions[new.current_index]
    exercise = state.plan[state.current_index]
    correct, target, applied = None, None, False
    if action == 'submit_answer':
        correct = grade(exercise, request.student_answer)
        q.attempts.append(LastAttempt(id=attempt_id, attempt_no=len(q.attempts) + 1,
                                     is_correct=correct, student_answer=request.student_answer))
        q.phase = 'resolved_correct' if correct else 'incorrect_feedback'
        q.wrong_after_hint3 |= not correct and q.hint_level == 3
        if correct and policy.grant_on_correct:
            q.can_explain_solution = q.show_answer = True
            q.permissions_reason = 'answered_correctly'
        elif not correct and len(q.attempts) <= 2:
            target = max(q.hint_level, len(q.attempts))
        applied = True
    elif action == 'retry_answer':
        q.phase, applied = 'awaiting_answer', True
    elif action == 'request_hint':
        target = q.hint_level + 1
    elif action == 'rephrase':
        if request.source_message_id != q.last_hint_message_id:
            raise TutorError('hint_source_not_current')
        if delivered:
            q.last_hint_message_id = message_id
            applied = True
    elif action == 'reveal_answer':
        q.phase, applied = 'resolved_revealed', True
        q.can_explain_solution = q.show_answer = True
        q.permissions_reason = 'approved_reveal_policy'
    elif action == 'next':
        new.current_index += 1
        applied = True
    elif action == 'go_to':
        new.current_index, applied = target_index, True
    elif action == 'finish_practice':
        # Nộp bài khi chưa xong hết: câu chưa giải được tính là chưa đạt.
        new.session_status, applied = 'completed', True
    if target and delivered:
        q.hint_level, q.last_hint_message_id = target, message_id
        applied = True
    if all(x.phase.startswith('resolved_') for x in new.questions):
        new.session_status = 'completed'
    return Effect(new, applied, correct, target)
