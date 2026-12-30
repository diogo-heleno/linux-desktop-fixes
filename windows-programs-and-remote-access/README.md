# Windows programs and remote access

Windows programs in their own windows on Linux, VPN, remote help.

| Improvement | Kind | State |
|---|---|---|
| [FreeRDP: windows out of place with several monitors, panel covered](freerdp-remoteapp-monitors/) | Code | Tested with the real client and a pretend Windows. **NOT yet tested on a real desktop** |
| [Several Windows programs over one connection](several-remoteapps-one-connection/), each under its own icon | Recipe | In use |
| [SoftEther VPN](softether-vpn-client/): only for the company network, and a watchdog for when it says "Connected" and carries nothing | Recipe and code | Recipe in use. The watchdog: private version installed, not seen acting yet. **This copy only ran in its test** |
| [RustDesk](rustdesk-only-when-asked/) that does not wait for connections all day | Recipe | Turning it off: in use. **Keeping it off after an update: NOT tested** |

"Private version" means that we use the same thing on our own PCs under other names. The copy here was translated and made general, and where it says so, that copy has not run on a real desktop yet.

[Back to all the groups](../README.md)
