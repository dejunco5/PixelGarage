import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";

// Collecting locks a vehicle's details; ask once before publishing it to the garage.
export default function CollectConfirmDialog({ open, onCancel, onConfirm }) {
  return (
    <AlertDialog open={open} onOpenChange={(o) => !o && onCancel()}>
      <AlertDialogContent data-testid="collect-confirm-dialog" className="rounded-2xl">
        <AlertDialogHeader>
          <AlertDialogTitle className="font-fredoka">Lock in this vehicle?</AlertDialogTitle>
          <AlertDialogDescription className="font-nunito">
            Collecting locks in the vehicle's details — make, model, year, trim, colour, type and the toy or
            fictional labels. They can't be edited later.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel data-testid="collect-confirm-cancel" className="btn-ghost-cozy btn-md">Keep editing</AlertDialogCancel>
          <AlertDialogAction data-testid="collect-confirm-ok" className="btn-primary-cozy btn-md" onClick={onConfirm}>
            Collect
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
