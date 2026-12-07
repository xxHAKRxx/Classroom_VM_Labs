// Lee Kusowski
// ClassroomVMApp
// 12-06-2026

import { useRef, useState } from 'react';
import { postJSON } from './api.js';
import Question from './Question.jsx';

// Column 2: the selected lab's tasks, as an accordion (one task open at a time).
// App gives it:
//   lab     the lab from /api/labs/<id>/, or null while it's loading
//   done    which tasks have been checked, e.g. { 1: true }
//   onDone  a function to call when a task's answers are checked
export default function TaskList({ lab, done, onDone, onAttemptSaved }) {
  // Which task is expanded: 0 = the first one, -1 = none.
  // (Hooks like useState must come before any early `return` below.)
  const [openIndex, setOpenIndex] = useState(0);
  const taskForms = useRef({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);
  const [submitNotice, setSubmitNotice] = useState(null);
  const [submissionResults, setSubmissionResults] = useState(null);

  // ---- Still loading ----
  if (lab === null) {
    return (
      <section className="tasks-sidebar bg-body-tertiary border-end">
        <div className="p-3 text-body-secondary small">Loading...</div>
      </section>
    );
  }

  // ---- Progress bar numbers, worked out from the props on every render ----
  const doneCount = lab.tasks.filter((task) => done[task.id]).length;
  const percent = lab.tasks.length > 0 ? (doneCount / lab.tasks.length) * 100 : 0;
  const allTasksDone = lab.tasks.length > 0 && doneCount === lab.tasks.length;
  const attemptLimitReached = (
    lab.max_attempts !== null && lab.attempts_used >= lab.max_attempts
  );

  async function handleTaskSubmit(event, task, index) {
    event.preventDefault(); // stop the browser's normal form submit, which would reload the page
    const answers = Object.fromEntries(new FormData(event.currentTarget));
    setSubmitError(null);
    setSubmitNotice(null);
    setIsSubmitting(true);

    try {
      const result = await postJSON(`/api/classroom/tasks/${task.id}/check/`, {
        answers,
      });
      setSubmissionResults((current) => ({
        ...current,
        [task.id]: result.results,
      }));
      onDone(task.id);
      setSubmitNotice(
        result.is_correct
          ? `All answers for Task ${index + 1} are correct.`
          : `Task ${index + 1} has incorrect answers. Review the marked questions and try again.`,
      );
      setOpenIndex(index + 1);
    } catch (error) {
      setSubmitError(error.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleExerciseSubmit() {
    if (!allTasksDone || attemptLimitReached || isSubmitting) return;

    setIsSubmitting(true);
    setSubmitError(null);
    setSubmitNotice(null);

    try {
      const answers = Object.fromEntries(
        lab.tasks.map((task) => {
          const form = taskForms.current[task.id];
          if (!form) {
            throw new Error(`Could not read answers for task ${task.id}.`);
          }
          return [task.id, Object.fromEntries(new FormData(form))];
        }),
      );
      const result = await postJSON('/api/classroom/exercise-attempts/', {
        lab_id: lab.id,
        answers,
      });
      onAttemptSaved(result.attempts_used);
      setSubmissionResults(result.results);
      const attemptScore = result.score === null
        ? 'No score is available for this Lab.'
        : `Lab score: ${result.score}% (${result.earned_points}/${result.max_points} points).`;
      const classroomScore = result.classroom_score === null
        ? 'No classroom score is available.'
        : `Your classroom score: ${result.classroom_score}% (${result.classroom_earned_points}/${result.classroom_max_points} points).`;
      setSubmitNotice(`Exercise attempt recorded. ${attemptScore} ${classroomScore}`);
      setOpenIndex(0);
      window.location.assign(result.redirect_url);
    } catch (error) {
      setSubmitError(error.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="tasks-sidebar bg-body-tertiary border-end">
      {/* ---- Header: lab title, description, progress bar ---- */}
      <div className="p-3 border-bottom bg-body">
        <h5 className="mb-1">{lab.title}</h5>
        <p className="text-body-secondary small mb-2">{lab.description}</p>
        <div className="d-flex align-items-center gap-2">
          {/* In JSX, `style` takes a JavaScript object, hence the double braces */}
          <div className="progress flex-grow-1" style={{ height: '6px' }}>
            <div className="progress-bar" style={{ width: `${percent}%` }}></div>
          </div>
          <small className="text-body-secondary">
            {doneCount}/{lab.tasks.length}
          </small>
        </div>
        <p className="text-body-secondary small mt-2 mb-0">
          Exercise attempts: {lab.attempts_used}
          {lab.max_attempts !== null && ` / ${lab.max_attempts}`}
        </p>
      </div>

      {/* ---- The tasks ---- */}
      <div className="tasks-body p-3">
        {/* `condition && <jsx>` only draws the JSX when the condition is true */}
        {lab.tasks.length === 0 && (
          <div className="text-body-secondary small text-center py-5">No tasks defined for this lab yet.</div>
        )}

        <div className="accordion">
          {lab.tasks.map((task, index) => {
            const isOpen = index === openIndex;
            const taskResults = submissionResults?.[task.id];
            const hasIncorrectAnswer = taskResults
              && Object.values(taskResults).some((isCorrect) => !isCorrect);
            return (
              <div className="accordion-item" key={task.id}>
                {/* Clickable task header: opens this task, or closes it if it's already open */}
                <h2 className="accordion-header">
                  <button
                    type="button"
                    className={'accordion-button py-2' + (isOpen ? '' : ' collapsed')}
                    onClick={() => setOpenIndex(isOpen ? -1 : index)}
                  >
                    <span className="task-status me-2">
                      {/* Red x marks incorrect answers; otherwise show checked or unchecked. */}
                      {hasIncorrectAnswer ? (
                        <i className="bi bi-x-circle-fill text-danger" aria-label="Incorrect answers"></i>
                      ) : done[task.id] ? (
                        <i className="bi bi-check-circle-fill text-success"></i>
                      ) : (
                        <i className="bi bi-circle text-body-tertiary"></i>
                      )}
                    </span>
                    <span className="small fw-semibold">
                      Task {index + 1}: {task.title}
                    </span>
                  </button>
                </h2>

                {/* Task body. Closed tasks are hidden with Bootstrap's "collapse" CSS
                    class instead of being removed, so typed answers aren't lost. */}
                <div className={'accordion-collapse collapse' + (isOpen ? ' show' : '')}>
                  <div className="accordion-body small">
                    <h6 className="text-uppercase text-body-secondary small fw-bold">Instructions</h6>
                    {/* The instructions are HTML written by the instructor in the Django admin.
                        This shows them as HTML instead of as text (see the guide). */}
                    <div dangerouslySetInnerHTML={{ __html: task.instructions }} />
                    <hr />
                    <h6 className="text-uppercase text-body-secondary small fw-bold">Questions</h6>
                    <form
                      ref={(form) => {
                        taskForms.current[task.id] = form;
                      }}
                      onChange={() => {
                        setSubmissionResults((current) => {
                          const updated = { ...current };
                          delete updated[task.id];
                          return updated;
                        });
                        setSubmitNotice(null);
                        onDone(task.id, false);
                      }}
                      onSubmit={(event) => handleTaskSubmit(event, task, index)}
                    >
                      <fieldset
                        className="border-0 p-0 m-0"
                        disabled={attemptLimitReached || isSubmitting}
                      >
                        {task.questions.map((question) => (
                          <Question
                            key={question.id}
                            question={question}
                            isCorrect={submissionResults?.[task.id]?.[question.id]}
                          />
                        ))}
                        <div className="d-flex justify-content-end">
                          <button
                            type="submit"
                            className="btn btn-sm btn-primary"
                            disabled={attemptLimitReached}
                          >
                            {done[task.id] ? 'Check again' : 'Check answers'}
                          </button>
                        </div>
                      </fieldset>
                    </form>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
      <div className="p-3 border-top bg-body-tertiary">
        {!allTasksDone && !attemptLimitReached && (
          <p className="small text-body-secondary mb-2">
            Check answers for every task above to enable exercise submission.
          </p>
        )}
        {attemptLimitReached && (
          <div className="alert alert-warning mb-2" role="status">
            You have reached the attempt limit for this exercise.
          </div>
        )}
        {submitError && (
          <div className="alert alert-danger mb-2" role="alert">
            {submitError}
          </div>
        )}
        {submitNotice && (
          <div className="alert alert-success mb-2" role="status">
            {submitNotice}
          </div>
        )}
        <div className="d-flex justify-content-end">
          <button
            type="button"
            className="btn btn-primary"
            disabled={!allTasksDone || attemptLimitReached || isSubmitting}
            onClick={handleExerciseSubmit}
          >
            {isSubmitting ? 'Submitting exercise...' : 'Submit'}
          </button>
        </div>
      </div>
    </section>
  );
}