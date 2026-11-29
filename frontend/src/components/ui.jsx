// Small design-system layer. Behaviour (keyboard, focus, ARIA, popovers) comes from Radix UI;
// icons come from Lucide; the look lives in styles.css. Pages import from here, never from Radix directly.
import { AlertDialog, DropdownMenu, Select, Slider, Switch, ToggleGroup, Tooltip } from "radix-ui";
import { Check, ChevronDown, CircleAlert, CircleCheck, Info, LoaderCircle, TriangleAlert } from "lucide-react";

export const Spinner = ({ size = 16 }) => <LoaderCircle className="spin" size={size} aria-hidden="true" />;

export function Button({ variant = "secondary", size = "md", icon: Icon, loading = false, children, className = "", ...props }) {
  return (
    <button type="button" className={`btn ${variant} ${size} ${className}`} disabled={props.disabled || loading} {...props}>
      {loading ? <Spinner size={15} /> : Icon && <Icon size={15} aria-hidden="true" />}
      {children}
    </button>
  );
}

// A button with only an icon: it always has a tooltip and an aria-label.
export function IconButton({ label, icon: Icon, variant = "ghost", ...props }) {
  return (
    <Tooltip.Root>
      <Tooltip.Trigger asChild>
        <button type="button" className={`btn ${variant} icon`} aria-label={label} {...props}>
          <Icon size={15} aria-hidden="true" />
        </button>
      </Tooltip.Trigger>
      <Tooltip.Portal>
        <Tooltip.Content className="tooltip" sideOffset={6}>{label}</Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  );
}

const BANNER_ICONS = { error: CircleAlert, warn: TriangleAlert, ok: CircleCheck, info: Info };
export function Banner({ tone = "info", children }) {
  const Icon = BANNER_ICONS[tone];
  return (
    <div className={`banner ${tone}`} role={tone === "error" ? "alert" : "status"}>
      <Icon size={16} aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}

const STATE_LABEL = { queued: "Waiting", running: "Working", ready: "Ready to edit", rendering: "Rendering", error: "Failed" };
export function StatusBadge({ state }) {
  return <span className={`status ${state}`}><i aria-hidden="true" />{STATE_LABEL[state] ?? state}</span>;
}

// as="label" for a plain <input> (clicking the text focuses it); the default <div> is for Radix controls.
export function Field({ label, hint, as: Tag = "div", children }) {
  return (
    <Tag className="field">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="hint">{hint}</span>}
    </Tag>
  );
}

export function Toggle({ checked, onCheckedChange, children, title }) {
  return (
    <label className="toggle" title={title}>
      <Switch.Root className="switch" checked={checked} onCheckedChange={onCheckedChange}>
        <Switch.Thumb className="switch-thumb" />
      </Switch.Root>
      <span>{children}</span>
    </label>
  );
}

export function SliderField({ label, value, min, max, step, onChange, disabled, unit = "" }) {
  return (
    <div className={`slider-field${disabled ? " disabled" : ""}`}>
      <div className="slider-head">
        <span className="label">{label}</span>
        <span className="value">{value}{unit}</span>
      </div>
      <Slider.Root className="slider" value={[value]} min={min} max={max} step={step} disabled={disabled}
                   onValueChange={([v]) => onChange(v)} aria-label={label}>
        <Slider.Track className="slider-track"><Slider.Range className="slider-range" /></Slider.Track>
        <Slider.Thumb className="slider-thumb" />
      </Slider.Root>
    </div>
  );
}

// options: [{ value, label, swatch? }]
export function SelectField({ value, onValueChange, options, label, compact = false }) {
  const current = options.find((o) => o.value === value);
  return (
    <Select.Root value={value} onValueChange={onValueChange}>
      <Select.Trigger className={`select-trigger${compact ? " compact" : ""}`} aria-label={label}>
        <span className="select-value">
          {current?.swatch && <i className="swatch" style={{ background: current.swatch }} aria-hidden="true" />}
          {current?.label}
        </span>
        <Select.Icon><ChevronDown size={14} aria-hidden="true" /></Select.Icon>
      </Select.Trigger>
      <Select.Portal>
        <Select.Content className="menu" position="popper" sideOffset={6}>
          <Select.Viewport>
            {options.map((o) => (
              <Select.Item key={o.value} value={o.value} className="menu-item">
                {o.swatch && <i className="swatch" style={{ background: o.swatch }} aria-hidden="true" />}
                <Select.ItemText>{o.label}</Select.ItemText>
                <Select.ItemIndicator className="menu-check"><Check size={14} aria-hidden="true" /></Select.ItemIndicator>
              </Select.Item>
            ))}
          </Select.Viewport>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  );
}

// A row of mutually exclusive choices (like Vercel's segmented control). options: [{ value, label, icon? }]
export function Segmented({ value, onValueChange, options, label }) {
  return (
    <ToggleGroup.Root className="segmented" type="single" value={value} aria-label={label}
                      onValueChange={(v) => v && onValueChange(v)}>
      {options.map(({ value: v, label: text, icon: Icon }) => (
        <ToggleGroup.Item key={v} value={v} className="segment">
          {Icon && <Icon size={14} aria-hidden="true" />}{text}
        </ToggleGroup.Item>
      ))}
    </ToggleGroup.Root>
  );
}

export function ConfirmDialog({ trigger, title, description, confirmLabel, onConfirm }) {
  return (
    <AlertDialog.Root>
      <AlertDialog.Trigger asChild>{trigger}</AlertDialog.Trigger>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className="overlay-bg" />
        <AlertDialog.Content className="dialog">
          <AlertDialog.Title className="dialog-title">{title}</AlertDialog.Title>
          <AlertDialog.Description className="dialog-text">{description}</AlertDialog.Description>
          <div className="dialog-actions">
            <AlertDialog.Cancel asChild><Button>Cancel</Button></AlertDialog.Cancel>
            <AlertDialog.Action asChild><Button variant="danger" onClick={onConfirm}>{confirmLabel}</Button></AlertDialog.Action>
          </div>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  );
}

// items: [{ label, icon, href }]
export function LinkMenu({ trigger, title, items }) {
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>{trigger}</DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content className="menu" align="end" sideOffset={6}>
          {title && <DropdownMenu.Label className="menu-label">{title}</DropdownMenu.Label>}
          {items.map(({ label, icon: Icon, href }) => (
            <DropdownMenu.Item key={label} asChild className="menu-item">
              <a href={href}><Icon size={14} aria-hidden="true" />{label}</a>
            </DropdownMenu.Item>
          ))}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}