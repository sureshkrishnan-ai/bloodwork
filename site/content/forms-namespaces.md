# Several forms and namespaces

Each form is its own set of files and its own Blood type. All of them live in the package's one namespace.

## What a form brings

For a form named `OrderForm`:

| Item | Name |
|---|---|
| form file | `order_form.form` |
| your unit | `order_form.blood` |
| generated | `gen/order_form.gen.blood`, `gen/order_form.host.gen.blood` |
| the form struct | `OrderForm` |
| your data | `OrderFormData`, in the unit |
| constants | `ORDER_FORM_CAPTION`, `ORDER_FORM_W`, `ORDER_FORM_H` |
| open it | `order_form_run()` |
| in handlers | `mut frmOrder: OrderForm` |

The handler parameter drops a trailing `Form` and adds `frm`: `MainForm` → `frmMain`, `OrderForm` → `frmOrder`,
`Form2` → `frmForm2`, `Settings` → `frmSettings`.

## Adding a form

**Project › Form** (or **File › New › Form**) asks for:

| Field | Is |
|---|---|
| Form name | CapWords: a capital letter, then letters and digits (`OrderForm`) |
| Window, Page, Bottom sheet, Dialog | how the form should show (not used by Visual Blood yet) |

Bloodwork writes the `.form` (400 × 300), the unit and the generated files next to the main form.

> In this version the dialog then shows the error `'file'` instead of closing. The files are written: press
> Cancel and open the new form with **View › Forms…** (Shift+F12).

Every form opens as its own window today, whatever you pick there.

## Opening a form

A form opens with its `_run()` function, which needs the window host and the file system. Only `main` has them, so
forms are opened from `main`, one after another:

```blood
namespace shop

pub fn main() -> u8 {
    provide { std.sys.SystemFs } { provide { ui.WindowHost } {
        welcome_form_run()
        main_form_run()
    } }
}
```

`welcome_form_run()` returns when its window closes; then the main form opens. Each `_run()` starts its form as
designed (`WelcomeForm {}`); forms do not pass data to each other.

The **main form** is the one `main` opens first: Bloodwork finds the first `<form>_run()` call in a file with
`fn main`. It opens first in the designer.

## The namespace

Every file of the package starts with the same `namespace` line. Bloodwork writes it into generated files too: it
takes it from the `namespace` line of the other `.blood` files next to the form, or else the package name.

```blood
namespace shop
```

One namespace means one set of names for the whole package:

| Must be unique in the package | Why |
|---|---|
| form names | each is a struct (`OrderForm`) |
| handler names | handlers are plain functions; `btn_ok_click` in two units clashes |
| your helper functions and types | the same |

Control names only need to be unique in their form. But the default handler name comes from the control name, so
two forms with a `btn_ok` both get `btn_ok_click`. Give controls a form-specific name (`btn_order_ok`), or type a
different handler name in the Events tab.

## Today's limit: one form per package

A package with two forms does not build yet. Each generated form file defines the same helper,
`show_number`, and Blood rejects the second one:

```text
[load] rejected duplicate_definition: `shop.show_number` is declared in shop/gen/about_form.gen.blood
and shop/gen/main_form.gen.blood
```

Until that is fixed, keep one form per package. For several screens in one window, use a [Tabs](../bloodcell/c-tabs.html) control
and change what the form shows from the chosen tab, or write the app with `cell.Ui`
([Screens and navigation](../bloodcell/g-screens.html)).

The Android build also takes one form: the package's `main_form.form`.
