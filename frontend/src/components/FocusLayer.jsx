import { FocusScope } from "@radix-ui/react-focus-scope";

// Wrap a custom pop-up portaled to <body> (Report, render screen): pauses a Radix focus trap
// underneath (the phone info drawer) while open, focuses `focusRef` inside the pop-up, and on
// close returns focus to the control that opened it.
export default function FocusLayer({ focusRef, children }) {
  return (
    <FocusScope
      asChild
      onMountAutoFocus={(e) => {
        e.preventDefault();
        const el = focusRef?.current;
        if (el && !el.contains(document.activeElement)) el.focus({ preventScroll: true });
      }}
    >
      {children}
    </FocusScope>
  );
}
