/* A pretend Windows for testing RemoteApp windows: only what decides WHERE a
 * window is drawn and WHERE a click lands. It talks to the real client through
 * the server library of FreeRDP.
 *
 * Coordinates are those of Windows. Window positions count from the main
 * monitor and may be negative. The mouse counts from the top left corner of
 * the whole desktop.
 *
 *   fake-rail-server <cert.pem> <key.pem> <user> <password>
 *
 * Commands on standard input:
 *   dialog <n>   a small window in the middle of monitor n
 *   menu <n>     a window without a title on monitor n
 *   normal       the main window, 900x600
 *   full         the main window, as big as the monitor, in an ordinary state
 *   max          the main window, maximized
 *
 * It prints LISTENING, READY, MONITOR, WORKAREA, MOVED,
 * SHOWN <window> <x> <y> (from the top left corner of the whole desktop) and
 * CLICK <x> <y> <window that was there>.
 *
 * Licence: MIT */
#include <freerdp/channels/channels.h>
#include <freerdp/channels/wtsvc.h>
#include <freerdp/crypto/certificate.h>
#include <freerdp/crypto/privatekey.h>
#include <freerdp/freerdp.h>
#include <freerdp/listener.h>
#include <freerdp/server/rail.h>
#include <freerdp/window.h>
#include <winpr/ntlm.h>
#include <winpr/ssl.h>
#include <winpr/string.h>
#include <winpr/synch.h>
#include <winpr/thread.h>
#include <winpr/wtsapi.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define SAY(...) do { printf(__VA_ARGS__); printf("\n"); fflush(stdout); } while (0)

#define STYLE_VISIBLE 0x10000000
#define STYLE_NORMAL 0x00CF0000 /* title, border, minimize, maximize */
#define STYLE_DIALOG 0x00C80000 /* title and border */
#define STYLE_POPUP 0x80000000
#define STYLE_MAXIMIZED 0x01000000
#define SAM_FILE "/tmp/fake-rail-server.sam"

typedef struct
{
	rdpContext base;
	HANDLE channels;
	RailServerContext* rail;
	BOOL active, started, ready;
} Peer;

typedef struct
{
	UINT32 id;
	const char* name;
	int x, y, w, h;
	BOOL exists;
	volatile BOOL moved;
} Win;

typedef struct { int x, y, w, h; } Rect;

enum { MAIN, DIALOG, MENU, WINDOWS };
static Win windows[WINDOWS] = {
	{ 0x10001, "Main", 0, 0, 0, 0, FALSE, FALSE },
	{ 0x10002, "Dialog", 0, 0, 246, 123, FALSE, FALSE },
	{ 0x10003, "Menu", 0, 0, 180, 200, FALSE, FALSE },
};
static Rect monitors[16], work_area;
static int monitor_count, desktop_x, desktop_y;
static const char *cert_file, *key_file;

static BOOL show(Peer* peer, Win* w, UINT32 style, UINT32 state)
{
	WINDOW_ORDER_INFO order = { 0 };
	WINDOW_STATE_ORDER s = { 0 };
	const BOOL is_new = !w->exists;
	size_t length = 0;
	WCHAR* title = ConvertUtf8ToWCharAlloc(w->name, &length);
	RECTANGLE_16 all = { 0, 0, (UINT16)w->w, (UINT16)w->h };

	order.windowId = w->id;
	order.fieldFlags = WINDOW_ORDER_TYPE_WINDOW | (is_new ? WINDOW_ORDER_STATE_NEW : 0) | WINDOW_ORDER_FIELD_STYLE |
	                   WINDOW_ORDER_FIELD_SHOW | WINDOW_ORDER_FIELD_TITLE | WINDOW_ORDER_FIELD_CLIENT_AREA_OFFSET |
	                   WINDOW_ORDER_FIELD_CLIENT_AREA_SIZE | WINDOW_ORDER_FIELD_WND_OFFSET |
	                   WINDOW_ORDER_FIELD_WND_CLIENT_DELTA | WINDOW_ORDER_FIELD_WND_SIZE |
	                   WINDOW_ORDER_FIELD_VIS_OFFSET | WINDOW_ORDER_FIELD_VISIBILITY;
	s.style = STYLE_VISIBLE | style;
	s.showState = state;
	s.titleInfo.length = (UINT16)(length * 2);
	s.titleInfo.string = title;
	s.clientOffsetX = s.windowOffsetX = s.visibleOffsetX = w->x;
	s.clientOffsetY = s.windowOffsetY = s.visibleOffsetY = w->y;
	s.clientAreaWidth = s.windowWidth = (UINT32)w->w;
	s.clientAreaHeight = s.windowHeight = (UINT32)w->h;
	s.numVisibilityRects = 1;
	s.visibilityRects = &all;

	rdpUpdate* u = peer->base.update;
	const BOOL ok = u->BeginPaint(&peer->base) &&
	                (is_new ? u->window->WindowCreate : u->window->WindowUpdate)(&peer->base, &order, &s) &&
	                u->EndPaint(&peer->base);
	free(title);
	w->exists = TRUE;
	SAY("SHOWN %s %d %d", w->name, w->x - desktop_x, w->y - desktop_y);
	return ok;
}

/* Windows moves the window where it was told, and says so. */
static BOOL confirm_move(Peer* peer, Win* w)
{
	WINDOW_ORDER_INFO order = { 0 };
	WINDOW_STATE_ORDER s = { 0 };
	rdpUpdate* u = peer->base.update;

	w->moved = FALSE;
	order.windowId = w->id;
	order.fieldFlags = WINDOW_ORDER_TYPE_WINDOW | WINDOW_ORDER_FIELD_WND_OFFSET | WINDOW_ORDER_FIELD_WND_SIZE;
	s.windowOffsetX = w->x;
	s.windowOffsetY = w->y;
	s.windowWidth = (UINT32)w->w;
	s.windowHeight = (UINT32)w->h;
	return u->BeginPaint(&peer->base) && u->window->WindowUpdate(&peer->base, &order, &s) && u->EndPaint(&peer->base);
}

static BOOL hide(Peer* peer, Win* w)
{
	const WINDOW_ORDER_INFO order = { .windowId = w->id, .fieldFlags = WINDOW_ORDER_TYPE_WINDOW | WINDOW_ORDER_STATE_DELETED };
	rdpUpdate* u = peer->base.update;

	if (!w->exists)
		return TRUE;
	w->exists = FALSE;
	return u->BeginPaint(&peer->base) && u->window->WindowDelete(&peer->base, &order) && u->EndPaint(&peer->base);
}

static void place(Win* w, Rect r)
{
	w->x = r.x;
	w->y = r.y;
	w->w = r.w;
	w->h = r.h;
}

/* The work area the client gave, if it fits in the main monitor. Otherwise the
 * whole monitor, which is what we saw a real Windows 11 do. */
static Rect maximized(void)
{
	const Rect m = monitors[0], a = work_area;
	const BOOL fits = a.w && a.x >= m.x && a.y >= m.y && a.x + a.w <= m.x + m.w && a.y + a.h <= m.y + m.h;
	return fits ? a : m;
}

static BOOL command(Peer* peer, const char* line)
{
	int n = 0;
	Win* w = NULL;

	if (sscanf(line, "dialog %d", &n) == 1 && n >= 0 && n < monitor_count)
	{
		w = &windows[DIALOG];
		if (!hide(peer, w))
			return FALSE;
		w->x = monitors[n].x + (monitors[n].w - w->w) / 2;
		w->y = monitors[n].y + (monitors[n].h - w->h) / 2;
		return show(peer, w, STYLE_DIALOG, WINDOW_SHOW);
	}
	if (sscanf(line, "menu %d", &n) == 1 && n >= 0 && n < monitor_count)
	{
		w = &windows[MENU];
		if (!hide(peer, w))
			return FALSE;
		w->x = monitors[n].x + 40;
		w->y = monitors[n].y + 60;
		return show(peer, w, STYLE_POPUP, WINDOW_SHOW);
	}

	w = &windows[MAIN];
	if (strcmp(line, "normal") == 0)
	{
		place(w, (Rect){ monitors[0].x + 200, monitors[0].y + 150, 900, 600 });
		return show(peer, w, STYLE_NORMAL, WINDOW_SHOW);
	}
	if (strcmp(line, "full") == 0)
	{
		place(w, monitors[0]);
		return show(peer, w, STYLE_NORMAL, WINDOW_SHOW);
	}
	if (strcmp(line, "max") == 0)
	{
		place(w, maximized());
		return show(peer, w, STYLE_NORMAL | STYLE_MAXIMIZED, WINDOW_SHOW_MAXIMIZED);
	}
	return TRUE;
}

static UINT on_exec(RailServerContext* rail, const RAIL_EXEC_ORDER* exec)
{
	static WCHAR name[] = { 'x' };
	RAIL_EXEC_RESULT_ORDER result = { 0 };
	result.flags = exec->flags;
	result.execResult = RAIL_EXEC_S_OK;
	result.exeOrFile.length = 2;
	result.exeOrFile.string = name;
	(void)rail->ServerExecResult(rail, &result);
	((Peer*)rail->custom)->ready = TRUE;
	SAY("READY");
	return CHANNEL_RC_OK;
}

static UINT on_sysparam(RailServerContext* rail, const RAIL_SYSPARAM_ORDER* p)
{
	(void)rail;
	if (p->params & SPI_MASK_SET_WORK_AREA)
	{
		work_area.x = (INT16)p->workArea.left;
		work_area.y = (INT16)p->workArea.top;
		work_area.w = (INT16)p->workArea.right - work_area.x;
		work_area.h = (INT16)p->workArea.bottom - work_area.y;
		SAY("WORKAREA %d %d %d %d", work_area.x, work_area.y, work_area.w, work_area.h);
	}
	return CHANNEL_RC_OK;
}

static UINT on_window_move(RailServerContext* rail, const RAIL_WINDOW_MOVE_ORDER* m)
{
	(void)rail;
	for (int i = 0; i < WINDOWS; i++)
	{
		Win* w = &windows[i];
		if (w->id != m->windowId)
			continue;
		place(w, (Rect){ m->left, m->top, m->right - m->left, m->bottom - m->top });
		w->moved = TRUE;
		SAY("MOVED %s %d %d %d %d", w->name, w->x, w->y, w->w, w->h);
	}
	return CHANNEL_RC_OK;
}

static UINT on_syscommand(RailServerContext* r, const RAIL_SYSCOMMAND_ORDER* o) { (void)r; SAY("SYSCOMMAND %04x", o->command); return CHANNEL_RC_OK; }
static UINT on_handshake(RailServerContext* r, const RAIL_HANDSHAKE_ORDER* o) { (void)r; (void)o; return CHANNEL_RC_OK; }
static UINT on_status(RailServerContext* r, const RAIL_CLIENT_STATUS_ORDER* o) { (void)r; (void)o; return CHANNEL_RC_OK; }
static UINT on_activate(RailServerContext* r, const RAIL_ACTIVATE_ORDER* o) { (void)r; (void)o; return CHANNEL_RC_OK; }
static UINT on_language(RailServerContext* r, const RAIL_LANGUAGEIME_INFO_ORDER* o) { (void)r; (void)o; return CHANNEL_RC_OK; }
static UINT on_langbar(RailServerContext* r, const RAIL_LANGBAR_INFO_ORDER* o) { (void)r; (void)o; return CHANNEL_RC_OK; }

static BOOL on_mouse(rdpInput* input, UINT16 flags, UINT16 x, UINT16 y)
{
	(void)input;
	if ((flags & PTR_FLAGS_BUTTON1) && (flags & PTR_FLAGS_DOWN))
	{
		const int wx = x + desktop_x, wy = y + desktop_y;
		const char* hit = "nothing";
		for (int i = 0; i < WINDOWS; i++) /* the last one is on top */
		{
			const Win* w = &windows[i];
			if (w->exists && wx >= w->x && wx < w->x + w->w && wy >= w->y && wy < w->y + w->h)
				hit = w->name;
		}
		SAY("CLICK %d %d %s", wx, wy, hit);
	}
	return TRUE;
}
static BOOL on_mouse_ex(rdpInput* i, UINT16 f, UINT16 x, UINT16 y) { (void)i; (void)f; (void)x; (void)y; return TRUE; }
static BOOL on_key(rdpInput* i, UINT16 f, UINT8 c) { (void)i; (void)f; (void)c; return TRUE; }
static BOOL on_sync(rdpInput* i, UINT32 f) { (void)i; (void)f; return TRUE; }

static BOOL on_connect(freerdp_peer* client)
{
	const rdpSettings* s = client->context->settings;
	monitor_count = (int)freerdp_settings_get_uint32(s, FreeRDP_MonitorCount);
	if (monitor_count > 16)
		monitor_count = 16;
	desktop_x = desktop_y = 0;
	for (int i = 0; i < monitor_count; i++)
	{
		const rdpMonitor* m = freerdp_settings_get_pointer_array(s, FreeRDP_MonitorDefArray, (size_t)i);
		monitors[i] = (Rect){ m->x, m->y, m->width, m->height };
		if (m->x < desktop_x)
			desktop_x = m->x;
		if (m->y < desktop_y)
			desktop_y = m->y;
	}
	if (!monitor_count)
	{
		monitor_count = 1;
		monitors[0] = (Rect){ 0, 0, (int)freerdp_settings_get_uint32(s, FreeRDP_DesktopWidth),
			                  (int)freerdp_settings_get_uint32(s, FreeRDP_DesktopHeight) };
	}
	for (int i = 0; i < monitor_count; i++)
		SAY("MONITOR %d %d %d %d", monitors[i].x, monitors[i].y, monitors[i].w, monitors[i].h);
	return TRUE;
}

static BOOL on_active(freerdp_peer* client)
{
	((Peer*)client->context)->active = TRUE;
	return TRUE;
}

static BOOL peer_new(freerdp_peer* client, rdpContext* context)
{
	(void)client;
	((Peer*)context)->channels = WTSOpenServerA((LPSTR)context);
	return ((Peer*)context)->channels != NULL;
}

static void peer_free(freerdp_peer* client, rdpContext* context)
{
	Peer* peer = (Peer*)context;
	(void)client;
	if (peer->rail)
	{
		(void)peer->rail->Stop(peer->rail);
		rail_server_context_free(peer->rail);
	}
	WTSCloseServer(peer->channels);
}

static BOOL start_rail(freerdp_peer* client, Peer* peer)
{
	RailServerContext* r = peer->rail = rail_server_context_new(peer->channels);
	if (!r)
		return FALSE;
	r->custom = peer;
	r->ClientExec = on_exec;
	r->ClientSysparam = on_sysparam;
	r->ClientWindowMove = on_window_move;
	r->ClientSyscommand = on_syscommand;
	r->ClientHandshake = on_handshake;
	r->ClientClientStatus = on_status;
	r->ClientActivate = on_activate;
	r->ClientLanguageImeInfo = on_language;
	r->ClientLangbarInfo = on_langbar;
	if (r->Start(r) != CHANNEL_RC_OK)
		return FALSE;

	Sleep(300);
	RAIL_HANDSHAKE_ORDER hello = { 26100 };
	(void)r->ServerHandshake(r, &hello);
	Sleep(300);
	WINDOW_ORDER_INFO order = { 0 };
	MONITORED_DESKTOP_ORDER desktop = { 0 };
	order.fieldFlags = WINDOW_ORDER_TYPE_DESKTOP | WINDOW_ORDER_FIELD_DESKTOP_ARC_COMPLETED;
	rdpUpdate* u = client->context->update;
	return u->BeginPaint(client->context) && u->window->MonitoredDesktop(client->context, &order, &desktop) &&
	       u->EndPaint(client->context);
}

static BOOL set_up(freerdp_peer* client)
{
	rdpSettings* s = client->context->settings;
	rdpInput* input = client->context->input;

	client->PostConnect = on_connect;
	client->Activate = on_active;
	input->MouseEvent = on_mouse;
	input->ExtendedMouseEvent = on_mouse_ex;
	input->KeyboardEvent = on_key;
	input->SynchronizeEvent = on_sync;
	return freerdp_settings_set_pointer_len(s, FreeRDP_RdpServerRsaKey, freerdp_key_new_from_file_enc(key_file, NULL), 1) &&
	       freerdp_settings_set_pointer_len(s, FreeRDP_RdpServerCertificate, freerdp_certificate_new_from_file(cert_file), 1) &&
	       freerdp_settings_set_string(s, FreeRDP_NtlmSamFile, SAM_FILE) &&
	       freerdp_settings_set_bool(s, FreeRDP_NlaSecurity, TRUE) &&
	       freerdp_settings_set_bool(s, FreeRDP_TlsSecurity, TRUE) &&
	       freerdp_settings_set_bool(s, FreeRDP_RdpSecurity, FALSE) &&
	       freerdp_settings_set_uint32(s, FreeRDP_ColorDepth, 32) &&
	       freerdp_settings_set_bool(s, FreeRDP_RemoteApplicationMode, TRUE) &&
	       freerdp_settings_set_uint32(s, FreeRDP_RemoteApplicationSupportLevel,
	                                   RAIL_LEVEL_SUPPORTED | RAIL_LEVEL_HANDSHAKE_EX_SUPPORTED) &&
	       freerdp_settings_set_uint32(s, FreeRDP_RemoteWndSupportLevel, 2 /* extended */) &&
	       freerdp_settings_set_bool(s, FreeRDP_SupportMonitorLayoutPdu, TRUE) && client->Initialize(client);
}

static BOOL read_commands(Peer* peer)
{
	static char line[256];
	static size_t length = 0;
	struct pollfd in = { STDIN_FILENO, POLLIN, 0 };

	while (peer->ready && poll(&in, 1, 0) > 0 && (in.revents & POLLIN) && read(STDIN_FILENO, &line[length], 1) == 1)
	{
		if (line[length] != '\n')
		{
			if (length < sizeof(line) - 1)
				length++;
			continue;
		}
		line[length] = 0;
		length = 0;
		if (!command(peer, line))
			return FALSE;
	}
	return TRUE;
}

static DWORD WINAPI serve(LPVOID arg)
{
	freerdp_peer* client = arg;
	client->ContextSize = sizeof(Peer);
	client->ContextNew = peer_new;
	client->ContextFree = peer_free;
	if (!freerdp_peer_context_new(client))
		return 1;
	Peer* peer = (Peer*)client->context;
	if (!set_up(client))
	{
		SAY("SETUP FAILED");
		return 1;
	}

	while (TRUE)
	{
		HANDLE events[33];
		DWORD n = client->GetEventHandles(client, events, 32);
		if (!n)
			break;
		events[n++] = WTSVirtualChannelManagerGetEventHandle(peer->channels);
		(void)WaitForMultipleObjects(n, events, FALSE, 50);
		if (!client->CheckFileDescriptor(client) || !WTSVirtualChannelManagerCheckFileDescriptor(peer->channels))
			break;
		if (peer->active && !peer->started && WTSVirtualChannelManagerIsChannelJoined(peer->channels, RAIL_SVC_CHANNEL_NAME))
		{
			peer->started = TRUE;
			if (!start_rail(client, peer))
				break;
		}
		for (int i = 0; i < WINDOWS; i++)
			if (windows[i].moved && !confirm_move(peer, &windows[i]))
				break;
		if (!read_commands(peer))
			break;
	}
	SAY("DISCONNECTED");
	client->Disconnect(client);
	freerdp_peer_context_free(client);
	freerdp_peer_free(client);
	return 0;
}

static BOOL on_accept(freerdp_listener* listener, freerdp_peer* client)
{
	(void)listener;
	HANDLE thread = CreateThread(NULL, 0, serve, client, 0, NULL);
	if (!thread)
		return FALSE;
	(void)CloseHandle(thread);
	return TRUE;
}

static BOOL write_sam(const char* user, char* password)
{
	BYTE hash[16] = { 0 };
	if (!NTOWFv1A(password, (UINT32)strlen(password), hash))
		return FALSE;
	FILE* f = fopen(SAM_FILE, "w");
	if (!f)
		return FALSE;
	fprintf(f, "%s:::", user);
	for (int i = 0; i < 16; i++)
		fprintf(f, "%02x", hash[i]);
	fprintf(f, ":::\n");
	fclose(f);
	return TRUE;
}

int main(int argc, char** argv)
{
	if (argc < 5)
		return 2;
	cert_file = argv[1];
	key_file = argv[2];
	/* first: the hash of the password needs the old algorithms this turns on */
	if (!WTSRegisterWtsApiFunctionTable(FreeRDP_InitWtsApi()) || !winpr_InitializeSSL(WINPR_SSL_INIT_DEFAULT))
		return 4;
	if (!write_sam(argv[3], argv[4]))
		return 3;
	WSADATA data;
	(void)WSAStartup(MAKEWORD(2, 2), &data);
	freerdp_listener* listener = freerdp_listener_new();
	listener->PeerAccepted = on_accept;
	if (!listener->Open(listener, "127.0.0.1", 3389))
		return 5;
	SAY("LISTENING");
	while (TRUE)
	{
		HANDLE events[32];
		DWORD n = listener->GetEventHandles(listener, events, 32);
		if (!n)
			break;
		(void)WaitForMultipleObjects(n, events, FALSE, INFINITE);
		if (!listener->CheckFileDescriptor(listener))
			break;
	}
	return 0;
}
