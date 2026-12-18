#!/usr/bin/python3
"""Calendar popup for the Waybar clock. Running it again while open closes it."""
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from threading import Thread

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("ECal", "2.0")
gi.require_version("EDataServer", "1.2")
from gi.repository import ECal, EDataServer, Gdk, GLib, Gtk, GtkLayerShell

THEME = Path.home() / ".config/themes/current/waybar.css"
CSS = """
* { font-family: "JetbrainsMono Nerd Font", monospace; }
window { background: transparent; }
#panel { background: @bg; color: @fg; border: 1px solid @border; border-radius: 14px; padding: 20px; }
#weekday { color: @blue; font-size: 15px; font-weight: 600; }
#date { color: @white; font-size: 24px; font-weight: 700; margin-bottom: 14px; }
#month { font-size: 16px; font-weight: 600; }
button { background: transparent; color: @fg; border: none; box-shadow: none; text-shadow: none;
         border-radius: 8px; padding: 4px 12px; font-size: 16px; }
button:hover, button:focus { background: @surface; color: @white; }
.head { color: @fg-dim; font-size: 13px; font-weight: 600; }
button.day { font-size: 15px; min-width: 60px; min-height: 42px; border-radius: 10px; padding: 0;
             border: 1px solid transparent; }
button.other { color: @fg-dim; }
button.selected { border-color: @blue; }
button.today { background: @blue; color: @bg; font-weight: 700; }
button.today.selected { border-color: @white; }
.dot { font-size: 9px; color: @yellow; }
.today .dot { color: @bg; }
#agenda { border-top: 1px solid @border; margin-top: 8px; padding-top: 12px; }
#agenda-day { color: @blue; font-size: 14px; font-weight: 600; }
.time, .note { color: @fg-dim; font-size: 14px; }
.event { font-size: 14px; }
scrolledwindow, viewport { background: transparent; }
"""


def split_days(start, end):
    """List the (day, time label) pairs an event covers. Its end is exclusive.

    >>> d = date(2026, 12, 18)
    >>> [(x.day, label) for x, label in split_days(d, date(2026, 12, 20))]
    [(18, 'All day'), (19, 'All day')]
    >>> split_days(d, d) == [(d, 'All day')]
    True
    >>> [(x.day, label) for x, label in split_days(datetime(2026, 12, 18, 10), datetime(2026, 12, 18, 11))]
    [(18, '10:00')]
    >>> [(x.day, label) for x, label in split_days(datetime(2026, 12, 18, 22), datetime(2026, 12, 19))]
    [(18, '22:00')]
    >>> [(x.day, label) for x, label in split_days(datetime(2026, 12, 18, 22), datetime(2026, 12, 20, 9))]
    [(18, '22:00'), (19, 'All day'), (20, 'to 09:00')]
    """
    if not isinstance(start, datetime):
        count = max((end - start).days, 1)
        return [(start + timedelta(days=i), "All day") for i in range(count)]

    first, last = start.date(), max(start, end - timedelta(microseconds=1)).date()
    days = [(first + timedelta(days=i), "All day") for i in range((last - first).days + 1)]
    days[-1] = (last, f"to {end:%H:%M}")
    days[0] = (first, f"{start:%H:%M}")
    return days


def to_python(when, default_zone):
    if when.is_date():
        return date(when.get_year(), when.get_month(), when.get_day())
    return datetime.fromtimestamp(when.as_timet_with_zone(when.get_timezone() or default_zone))


def visible_calendars():
    registry = EDataServer.SourceRegistry.new_sync(None)
    extension = EDataServer.SOURCE_EXTENSION_CALENDAR
    return [source for source in registry.list_enabled(extension)
            if source.get_extension(extension).get_selected()]


def read_events(source, first, last):
    """Return (day, sort key, time label, title) for each day an event covers."""
    # The maximum uint32 means "do not wait for the server"; cached events are returned either way.
    client = ECal.Client.connect_sync(source, ECal.ClientSourceType.EVENTS, 0xFFFFFFFF, None)
    zone = ECal.util_get_system_timezone()
    client.set_default_timezone(zone)
    events = []

    def add(component, start, end, *_):
        start, end = to_python(start, zone), to_python(end, zone)
        title = component.get_summary() or "(No title)"
        for day, label in split_days(start, end):
            events.append((day, "" if label == "All day" or label.startswith("to ") else label, label, title))
        return True

    midnight = [int(datetime.combine(day, time()).timestamp()) for day in (first, last + timedelta(days=1))]
    client.generate_instances_sync(*midnight, None, add)
    return events


class Calendar(Gtk.Application):
    def __init__(self):
        # The application id makes this single-instance: a second run re-activates the first.
        super().__init__(application_id="local.waybar.Calendar")
        self.window = None

    def do_activate(self):
        if self.window:
            self.quit()
            return

        css = Gtk.CssProvider()
        css.load_from_data((THEME.read_text() + CSS).encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER)

        # The window covers the screen below the bar, so clicks outside the panel reach it.
        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_visual(self.window.get_screen().get_rgba_visual())
        GtkLayerShell.init_for_window(self.window)
        GtkLayerShell.set_namespace(self.window, "waybar-calendar")
        GtkLayerShell.set_layer(self.window, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self.window, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                     GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(self.window, edge, True)
        self.window.connect("button-press-event", lambda *_: self.quit())
        self.window.connect("key-press-event", self.on_key)

        panel = Gtk.EventBox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=8)
        panel.connect("button-press-event", lambda *_: True)
        self.window.add(panel)

        box = Gtk.Box(name="panel", orientation=Gtk.Orientation.VERTICAL, spacing=4)
        panel.add(box)
        today = date.today()
        box.add(Gtk.Label(label=f"{today:%A}", name="weekday", xalign=0))
        box.add(Gtk.Label(label=f"{today.day} {today:%B %Y}", name="date", xalign=0))

        self.title = Gtk.Label(name="month")
        nav = Gtk.Box()
        nav.pack_start(self.button("‹", "Previous month", lambda *_: self.shift(-1)), False, False, 0)
        nav.set_center_widget(self.title)
        nav.pack_end(self.button("›", "Next month", lambda *_: self.shift(1)), False, False, 0)
        box.add(nav)

        self.grid = Gtk.Grid(column_homogeneous=True, column_spacing=2, row_spacing=2)
        # Only the days change month on scroll, so the event list can scroll on its own.
        days = Gtk.EventBox()
        days.add_events(Gdk.EventMask.SCROLL_MASK)
        days.connect("scroll-event", self.on_scroll)
        days.add(self.grid)
        box.add(days)

        agenda = Gtk.Box(name="agenda", orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.agenda_day = Gtk.Label(name="agenda-day", xalign=0)
        agenda.add(self.agenda_day)
        self.agenda = Gtk.Grid(column_spacing=14, row_spacing=6)
        scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, height_request=120)
        scroller.add(self.agenda)
        agenda.add(scroller)
        box.add(agenda)

        footer = Gtk.Box()
        footer.pack_start(self.button("Open Calendar", "Open this day in GNOME Calendar", self.open_calendar),
                          False, False, 0)
        footer.pack_end(self.button("Today", "Back to today", lambda *_: self.show_month(date.today())),
                        False, False, 0)
        box.add(footer)

        self.show_month(today)
        self.window.show_all()
        self.window.set_focus(None)

    def button(self, text, description, handler):
        button = Gtk.Button(label=text)
        button.get_accessible().set_name(description)
        button.connect("clicked", handler)
        return button

    def show_month(self, day):
        """Show the month containing day, with that day selected."""
        self.month = day.replace(day=1)
        self.title.set_text(f"{self.month:%B %Y}")
        for child in self.grid.get_children():
            child.destroy()

        monday = self.month - timedelta(days=self.month.weekday())
        self.cells = {}
        # Always six weeks, so the panel does not change height between months.
        for i in range(42):
            current = monday + timedelta(days=i)
            if i < 7:
                head = Gtk.Label(label=f"{current:%a}"[:2])
                head.get_style_context().add_class("head")
                self.grid.attach(head, i, 0, 1, 1)
            self.grid.attach(self.day_button(current), i % 7, i // 7 + 1, 1, 1)
        self.grid.show_all()

        self.events = defaultdict(list)
        self.loading, self.failed = True, False
        self.select(day)
        self.request = object()
        Thread(target=self.load, args=(self.request, monday, monday + timedelta(days=41)), daemon=True).start()

    def day_button(self, day):
        # The dot is laid over the button, so the number stays centred with or without it.
        dot = Gtk.Label(halign=Gtk.Align.CENTER, valign=Gtk.Align.END)
        dot.get_style_context().add_class("dot")
        content = Gtk.Overlay()
        content.add(Gtk.Label(label=str(day.day)))
        content.add_overlay(dot)
        content.set_overlay_pass_through(dot, True)
        button = self.button(None, f"{day:%A} {day.day} {day:%B}", lambda *_: self.select(day))
        button.add(content)

        style = button.get_style_context()
        style.add_class("day")
        if day.month != self.month.month:
            style.add_class("other")
        if day == date.today():
            style.add_class("today")
        self.cells[day] = button, dot
        return button

    def select(self, day):
        self.selected = day
        for current, (button, _dot) in self.cells.items():
            style = button.get_style_context()
            if current == day:
                style.add_class("selected")
            else:
                style.remove_class("selected")
        self.show_agenda()

    def show_agenda(self):
        self.agenda_day.set_text(f"{self.selected:%a} {self.selected.day} {self.selected:%b}")
        for child in self.agenda.get_children():
            child.destroy()

        events = sorted(self.events[self.selected])
        for row, (_key, label, title) in enumerate(events):
            self.agenda_label(label, "time", 0, row)
            self.agenda_label(title, "event", 1, row)
        if self.failed:
            self.agenda_label("Some calendars could not be loaded", "note", 0, len(events))
        elif self.loading:
            self.agenda_label("Loading…", "note", 0, len(events))
        elif not events:
            self.agenda_label("No events", "note", 0, 0)
        self.agenda.show_all()

    def agenda_label(self, text, style, column, row):
        label = Gtk.Label(label=text, xalign=0, yalign=0, wrap=True, max_width_chars=36)
        label.get_style_context().add_class(style)
        self.agenda.attach(label, column, row, 2 if style == "note" else 1, 1)

    def load(self, request, first, last):
        """Read every calendar in its own thread, so a slow one does not hold up the others."""
        failures = []

        def read(source):
            try:
                GLib.idle_add(self.add_events, request, read_events(source, first, last))
            except GLib.Error as error:
                print(f"{source.get_display_name()}: {error.message}", file=sys.stderr)
                failures.append(source)

        try:
            threads = [Thread(target=read, args=(source,), daemon=True) for source in visible_calendars()]
        except GLib.Error as error:
            print(error.message, file=sys.stderr)
            threads = []
            failures.append(None)
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        GLib.idle_add(self.finish_loading, request, bool(failures))

    def add_events(self, request, events):
        # Ignore results for a month that is no longer shown.
        if request is self.request:
            for day, *event in events:
                if day in self.cells:
                    self.events[day].append(tuple(event))
                    self.cells[day][1].set_text("●")
            self.show_agenda()

    def finish_loading(self, request, failed):
        if request is self.request:
            self.loading, self.failed = False, failed
            self.show_agenda()

    def open_calendar(self, _button):
        subprocess.Popen(["flatpak", "run", "org.gnome.Calendar", "--date", f"{self.selected:%x}"],
                         start_new_session=True)
        self.quit()

    def shift(self, months):
        index = self.month.year * 12 + self.month.month - 1 + months
        month = date(index // 12, index % 12 + 1, 1)
        today = date.today()
        self.show_month(today if month == today.replace(day=1) else month)

    def on_scroll(self, _widget, event):
        if event.direction == Gdk.ScrollDirection.UP:
            self.shift(-1)
        elif event.direction == Gdk.ScrollDirection.DOWN:
            self.shift(1)
        return True

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.quit()
            return True
        return False


if __name__ == "__main__":
    Calendar().run()
