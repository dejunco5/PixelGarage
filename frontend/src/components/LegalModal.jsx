import ResponsiveModal from "@/components/ResponsiveModal";
import TermsContent from "@/components/legal/TermsContent";
import PrivacyContent from "@/components/legal/PrivacyContent";

const DOCS = {
  terms: { title: "Terms of Service", Content: TermsContent, testid: "terms-modal" },
  privacy: { title: "Privacy Policy", Content: PrivacyContent, testid: "privacy-modal" },
};

// Shows Terms/Privacy inline instead of navigating away — critical on forms
// like sign-up, where leaving the page would drop whatever the user typed
// (target="_blank" links don't reliably open a separate tab in every context,
// e.g. an installed PWA or an in-app browser).
export default function LegalModal({ doc, onOpenChange }) {
  const entry = doc ? DOCS[doc] : null;

  return (
    <ResponsiveModal
      open={!!entry}
      onOpenChange={(open) => { if (!open) onOpenChange(); }}
      title={entry?.title}
      testid={entry?.testid}
    >
      {entry && <entry.Content />}
    </ResponsiveModal>
  );
}
