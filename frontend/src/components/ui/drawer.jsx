import * as React from "react"
import { Drawer as DrawerPrimitive } from "vaul"

import { cn } from "@/lib/utils"

const Drawer = ({
  shouldScaleBackground = true,
  repositionInputs = false,
  ...props
}) => (
  <DrawerPrimitive.Root
    shouldScaleBackground={shouldScaleBackground}
    repositionInputs={repositionInputs}
    {...props}
  />
)
Drawer.displayName = "Drawer"

const DrawerTrigger = DrawerPrimitive.Trigger

const DrawerPortal = DrawerPrimitive.Portal

const DrawerClose = DrawerPrimitive.Close

const DrawerOverlay = React.forwardRef(({ className, ...props }, ref) => (
  <DrawerPrimitive.Overlay
    ref={ref}
    className={cn("fixed inset-0 z-[2600] bg-black/80", className)}
    {...props} />
))
DrawerOverlay.displayName = DrawerPrimitive.Overlay.displayName

// Pop-ups portaled outside a dialog/drawer (e.g. ReportDialog) mark themselves with
// data-keep-parent-open so interacting with them doesn't close the dialog underneath.
const keepOpen = (handler) => (e) => {
  if (e.target?.closest?.("[data-keep-parent-open]")) e.preventDefault();
  else handler?.(e);
};

const DrawerContent = React.forwardRef(({ className, children, onInteractOutside, onPointerDownOutside, handleTestid, ...props }, ref) => (
  <DrawerPortal>
    <DrawerOverlay />
    <DrawerPrimitive.Content
      ref={ref}
      className={cn(
        "fixed inset-x-0 bottom-0 z-[2600] mt-24 flex h-auto flex-col rounded-t-[10px] border bg-background",
        className
      )}
      onInteractOutside={keepOpen(onInteractOutside)}
      onPointerDownOutside={keepOpen(onPointerDownOutside)}
      {...props}>
      <div data-testid={handleTestid} className="mx-auto mt-4 h-2 w-[100px] shrink-0 rounded-full bg-muted" />
      {/* Hidden for sighted users (swipe/tap outside closes); available to screen readers and keyboard focus. */}
      <DrawerPrimitive.Close
        data-testid="drawer-sr-close"
        className="sr-only focus:not-sr-only focus:absolute focus:right-3 focus:top-3 focus:rounded-full focus:bg-muted focus:px-3 focus:py-1.5 focus:font-fredoka focus:text-sm">
        Close
      </DrawerPrimitive.Close>
      {children}
    </DrawerPrimitive.Content>
  </DrawerPortal>
))
DrawerContent.displayName = "DrawerContent"

const DrawerHeader = ({
  className,
  ...props
}) => (
  <div
    className={cn("grid gap-1.5 p-4 text-center sm:text-left", className)}
    {...props} />
)
DrawerHeader.displayName = "DrawerHeader"

const DrawerFooter = ({
  className,
  ...props
}) => (
  <div className={cn("mt-auto flex flex-col gap-2 p-4", className)} {...props} />
)
DrawerFooter.displayName = "DrawerFooter"

const DrawerTitle = React.forwardRef(({ className, ...props }, ref) => (
  <DrawerPrimitive.Title
    ref={ref}
    className={cn("text-lg font-semibold leading-none tracking-tight", className)}
    {...props} />
))
DrawerTitle.displayName = DrawerPrimitive.Title.displayName

const DrawerDescription = React.forwardRef(({ className, ...props }, ref) => (
  <DrawerPrimitive.Description
    ref={ref}
    className={cn("text-sm text-muted-foreground", className)}
    {...props} />
))
DrawerDescription.displayName = DrawerPrimitive.Description.displayName

export {
  Drawer,
  DrawerPortal,
  DrawerOverlay,
  DrawerTrigger,
  DrawerClose,
  DrawerContent,
  DrawerHeader,
  DrawerFooter,
  DrawerTitle,
  DrawerDescription,
}
