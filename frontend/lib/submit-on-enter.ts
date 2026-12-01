/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

type EnterKeyEvent = {
  key: string;
  shiftKey: boolean;
  nativeEvent: { isComposing?: boolean };
  currentTarget: { form: { requestSubmit: () => void } | null };
  preventDefault: () => void;
};

// Chat boxes send on Enter and keep Shift+Enter for a new line. Enter that
// confirms an input-method candidate (Chinese, Japanese, Korean) never sends.
export function submitOnEnter(event: EnterKeyEvent): void {
  if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
  const form = event.currentTarget.form;
  if (!form) return;
  event.preventDefault();
  form.requestSubmit();
}
