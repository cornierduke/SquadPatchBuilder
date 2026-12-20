# Squad Patch Builder

Turn a transparent logo into a custom shoulder patch in the **Squad SDK**. Select a texture in your mod, choose **Tools → Quick Build Patch**, and inspect the result on a US Rifleman.

**Version 2.1.0** · Windows 64-bit · Tested with Squad SDK 10.7 / Unreal Engine 5.7.4

## Why this tool exists

The US Rifleman's sleeve samples a patch across the top and bottom edges of a texture. Assigning a square logo directly can split the design on the model. A working patch also needs the right material parameter, the soldier's default patch material, and the matching mesh slot.

Squad Patch Builder handles those steps together. It draws the logo across the texture boundary, creates a material instance using Squad's native patch material, and optionally sets both material references on a new soldier Blueprint. You can resize the design later without repeating the setup.

The editor scripts run on the modder's machine. Players only need the finished mod. The repository contains no Squad assets, logos, or compiled game files.

## Install

1. Close the editor. Download the plugin ZIP from [Releases](https://github.com/cornierduke/SquadPatchBuilder/releases) or use **Code → Download ZIP**.
2. Extract the folder containing `SquadPatchBuilder.uplugin` into the SDK's `Squad/Plugins` directory. Name that folder **SquadPatchBuilder**. If you downloaded GitHub's source ZIP, remove the branch or version suffix from the folder name.
3. Check the final path. It should end in `Squad/Plugins/SquadPatchBuilder/SquadPatchBuilder.uplugin`. The plugin sits beside the **Mods** folder.
4. Launch the SDK using `LaunchModSDK.bat`. Look under **Tools → Patch Builder** in the main editor window. The commands also register in the Texture2D context menu.

The plugin uses Unreal's **Python Editor Script Plugin** and **Editor Scripting Utilities**. Both are declared in the plugin descriptor. No separate Python installation, pip packages, or C++ compilation are needed. Startup registers the menus without creating or rebuilding any assets.

## Build your first patch

1. Prepare a square PNG with a transparent background. A 1024 × 1024 image is a good starting point. Pad rectangular artwork instead of stretching it.
2. Import it into your own mod under `Squad/Plugins/Mods`. For example, save `T_Fox` in `/MyMod/Patches`. Use an sRGB Texture2D with alpha preserved and virtual texture streaming off.
3. Wait for texture compilation to finish. Stop Play or Simulate and select the saved texture in the Content Browser.
4. Choose **Tools → Build or Adjust Patch...**. For a first test, leave diameter at **472**, both offsets at **0**, and both checkboxes enabled. Click **OK** to save.
5. In the generated Blueprint editor, open **Viewport** and inspect the right shoulder below the flag. If prompted, choose **Open Full Blueprint Editor**. Check the border against the flag and rolled cuff from multiple angles.

### Commands

| Command | What happens |
| --- | --- |
| **Build or Adjust Patch...** | Opens the settings dialog. OK writes the assets. Cancel leaves them unchanged. |
| **Quick Build Patch** | Saves immediately using the last settings for that logo, or the defaults on first use. |
| **Verify Patch** | Checks the generated atlas, material and applicable soldier bindings without saving. |

Select one logo at a time. You can also select a generated asset through the Tools menu. The builder uses its metadata to locate the original artwork.

### Files generated beside the source

| Example asset | Purpose |
| --- | --- |
| `T_Fox_ClanUV` | 1024 × 1024 texture laid out for the sleeve. The split thumbnail is intentional. |
| `MI_Fox_Patch` | Instance of `M_Master_Patch` with `ClanTexture` set to the generated texture. It inherits `SupporterTexture`. |
| `BP_Fox_PatchRifleman` | Optional child of `BP_Soldier_USA_Rifleman1` with both the default and mesh patch materials assigned. |

The builder identifies the patch slot from the parent mesh's material. It checks for exactly one matching slot before generating the soldier. It leaves the stock Blueprint and source artwork intact.

## Adjust the fit

| Setting | Default | How to use it |
| --- | --- | --- |
| Diameter | 472 px | Sets the size of the artwork square, including transparent margins. Try 400 for a smaller patch with the same center. |
| Horizontal offset | 0 px | Shifts the artwork across the texture. The artwork must stay inside the horizontal bounds. |
| Vertical offset | 0 px | Moves the design along the wrapped axis. |
| Create or update US Rifleman | On | Turn off to build only the texture and material. Existing soldiers using that material still reflect changes. |
| Open preview after saving | On | Opens the generated Blueprint, or the material when soldier creation is off. Turn off to select the result in the Content Browser. |

Settings are stored on each generated material. To change the artwork, reimport the original texture, save it, then run **Quick Build Patch**. The same asset paths keep existing references working.

## Use the patch in a playable mod

The generated soldier is a starting point. Reference it from a role used by your faction setup and layer. For another soldier, inspect its sleeve UVs and material slots before assigning the generated material. Other factions and uniform variants may need different offsets or a different layout.

This tool does not create roles, configure factions, assign patches by player ID, grant inventory items, or change vanilla servers. It does not cook or publish mods. Keep this editor plugin outside your Workshop payload.

Before shipping, test a possessed pawn, respawns, spectator views, multiple distances and a second client. Check accounts with and without cosmetics. Runtime cosmetic overrides and multiplayer visibility have not been verified.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Missing commands | Check the install path for a double folder, confirm the plugin is enabled under **Edit → Plugins**, restart and search Output Log for `[Patch Builder]`. A successful start logs `2.1.0 startup registration complete`. |
| Input rejected | Select one saved square Texture2D in your mod. Check sRGB, alpha and virtual texture settings. Save pending edits first. |
| Protected asset or name collision | Use a distinct source name. `Fox` and `T_Fox` generate the same output names. Avoid moving or renaming the source independently of its outputs. |
| Split thumbnail or clipped sleeve | Inspect the actual sleeve. If the border clips on the mesh, reduce diameter or adjust offsets. |
| Black box or blurry logo | Check PNG transparency, source resolution and texture compilation. Rebuild after streaming finishes. |
| Save or compile failure | Check Output Log and source control. Assets save individually, so earlier writes may have succeeded. Resolve pending edits before retrying. |

Back up your mod or use version control. The builder checks ownership metadata before overwriting outputs. Generated material and soldier patch settings can be replaced on a rebuild.

## Upgrade or remove

Close the SDK and replace the plugin folder to update. If you previously added a startup entry for the v2.0 installer, remove that entry. Version 2.1 registers itself on launch. It can reuse matching builder-owned assets. Legacy `patch.json` settings are not imported.

To uninstall, close the SDK and move the plugin folder outside `Squad/Plugins`. Generated assets stay in your mod.

## Development and testing

- `Content/Python/init_unreal.py` registers editor commands on startup.
- `Content/Python/spb_editor.py` handles the settings dialog, selection, per-logo settings and Blueprint generation.
- `Content/Python/spb_core.py` validates inputs, draws the texture, builds the material and verifies the result.

Tested in the Windows Squad SDK with the US Rifleman. Checks covered fresh startup, generating and rebuilding a patch, changing diameter from 472 to 400, retaining settings and verifying both soldier bindings. For a quick regression test, repeat those steps with a disposable logo, restart the SDK, then run **Verify Patch**.

When [reporting an issue](https://github.com/cornierduke/SquadPatchBuilder/issues), include the SDK version, source texture settings, reproduction steps and relevant Patch Builder log lines. Remove account identifiers, private paths and credentials before posting.

Squad Patch Builder is an independent community tool. It is not affiliated with or endorsed by Offworld Industries.

## License

Squad Patch Builder is available under the [MIT License](LICENSE). This license covers the plugin code and documentation. Squad SDK assets and artwork you import remain subject to their own licenses.
