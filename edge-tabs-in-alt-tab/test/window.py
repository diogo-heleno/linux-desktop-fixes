#!/usr/bin/python3
"""A window of another program: window.py <app id> <title>."""
import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

app = Gtk.Application(application_id=sys.argv[1])
app.connect("activate", lambda a: Gtk.ApplicationWindow(application=a, title=sys.argv[2], default_width=700,
                                                        default_height=500).present())
app.run([])
