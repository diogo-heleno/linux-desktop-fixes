/* A panel of 48 pixels at the bottom of one monitor. The window manager keeps
 * that space free, as it does for a real one.
 *   panel <x of the monitor> <width of the monitor> <height of the whole desktop>
 * Licence: MIT */
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <stdlib.h>

int main(int argc, char** argv)
{
	if (argc < 4)
		return 2;
	long x = atol(argv[1]), width = atol(argv[2]), bottom = atol(argv[3]);
	Display* d = XOpenDisplay(NULL);
	if (!d)
		return 1;
	Window w = XCreateSimpleWindow(d, DefaultRootWindow(d), (int)x, (int)bottom - 48, (unsigned)width, 48, 0, 0, 0x00ff00);
	Atom dock = XInternAtom(d, "_NET_WM_WINDOW_TYPE_DOCK", False);
	long strut[12] = { 0, 0, 0, 48, 0, 0, 0, 0, 0, 0, x, x + width - 1 };
	XSizeHints size = { .flags = USPosition | USSize, .x = (int)x, .y = (int)bottom - 48, .width = (int)width, .height = 48 };
	XChangeProperty(d, w, XInternAtom(d, "_NET_WM_WINDOW_TYPE", False), XA_ATOM, 32, PropModeReplace, (unsigned char*)&dock, 1);
	XChangeProperty(d, w, XInternAtom(d, "_NET_WM_STRUT_PARTIAL", False), XA_CARDINAL, 32, PropModeReplace, (unsigned char*)strut, 12);
	XChangeProperty(d, w, XInternAtom(d, "_NET_WM_STRUT", False), XA_CARDINAL, 32, PropModeReplace, (unsigned char*)strut, 4);
	XStoreName(d, w, "panel");
	XSetWMNormalHints(d, w, &size);
	XMapWindow(d, w);
	XEvent e;
	while (!XNextEvent(d, &e))
	{
	}
	return 0;
}
