# Squad Patch Builder

Turn a transparent logo into a shoulder patch for a soldier in the **Squad SDK**. Pick a Blueprint, adjust the fit, and the plugin creates the texture, material and a patched child Blueprint in your mod. The original soldier stays untouched.

[Download the latest release](https://github.com/cornierduke/SquadPatchBuilder/releases/latest) · [What's changed](https://github.com/cornierduke/SquadPatchBuilder/releases) · [Report a problem](https://github.com/cornierduke/SquadPatchBuilder/issues)

## What's new in 2.2

You can now pick a **stock or community soldier Blueprint**. The builder finds the patch slot on the mesh, even when the uniform uses a material instance or puts the patch in a different slot.

Each soldier gets a separate fit for the same logo. If the patch looks right on your US Army Rifleman but catches the cuff on your Marine, you can shrink the Marine's patch without touching the Army version.

## Install or update

Tested on Windows with Squad SDK 10.7 and Unreal Engine 5.7.4.

1. Close the SDK and download **SquadPatchBuilder-v2.2.0.zip** from the [v2.2.0 release](https://github.com/cornierduke/SquadPatchBuilder/releases/tag/v2.2.0).
2. Extract the **SquadPatchBuilder** folder into `Squad/Plugins`, alongside `Mods`. If you're upgrading, replace the old plugin folder. Leave the generated assets in your mod where they are.
3. Check that the descriptor is at `Squad/Plugins/SquadPatchBuilder/SquadPatchBuilder.uplugin`. If you used GitHub's source archive, rename the extracted folder to remove the branch or version suffix.
4. Start the SDK with `LaunchModSDK.bat`. The commands appear in the main editor's **Tools** menu under **Patch Builder**.

The plugin uses Unreal's Python Editor Script Plugin and Editor Scripting Utilities. You don't need to install Python separately or run a script each time the editor starts. If you added a startup entry for the old 2.0 installer, remove it to avoid loading both versions.

## Make your first patch

1. **Import your logo.** Start with a square transparent PNG. A 1024 × 1024 image works well. Pad rectangular artwork with transparency to keep its proportions.
2. **Save the texture in your mod.** For example, import `T_Fox` into `/MyMod/Patches`. Use an sRGB Texture2D with alpha preserved and virtual texture streaming off. Wait for compilation to finish and stop Play or Simulate.
3. **Choose a soldier.** Select the texture in the Content Browser and click **Tools → Choose Soldier and Build...**. Pick a Blueprint in **Target Blueprint** and click **OK**. If you're trying this for the first time, search for `BP_Soldier_USA_Rifleman1`.
4. **Check the fit settings.** The next window shows the soldier, slot number and material in its title. Try a diameter of **472** and both offsets at **0**. Leave both checkboxes enabled. Click **OK** to save or **Cancel** to back out.
5. **Look at the sleeve.** Open the Blueprint's **Viewport** tab. If Unreal opens a compact view, choose **Open Full Blueprint Editor**. On the US Rifleman, look below the flag on the right shoulder. Check the edges of the patch from the front and from below.

**Trying a second uniform?** Select the original logo again and repeat step 3 with a different soldier. To revisit an earlier fit, select one of its generated assets and choose **Tools → Build or Adjust Patch...**.

## Which command should I use?

| I want to… | Select | Choose under Tools |
| --- | --- | --- |
| Check a soldier before importing a logo | One soldier Blueprint | **Check Soldier Compatibility** |
| Pick a new target | A logo texture | **Choose Soldier and Build...** |
| Move or resize an existing patch | A generated asset or the logo and soldier together | **Build or Adjust Patch...** |
| Rebuild after reimporting artwork | A generated asset or the logo and soldier together | **Quick Build Patch** |
| Check saved material and soldier assignments | A generated asset | **Verify Patch** |

**Quick Build saves immediately.** With only a logo selected, it uses the last soldier you built for that logo on this machine. A new logo defaults to the US Army Rifleman. If you're unsure which soldier is active, use **Choose Soldier and Build...** first.

## How the fit works

The US Rifleman's sleeve wraps across the top and bottom edges of the texture. That's why the generated thumbnail can show two pieces of the logo. They meet on the sleeve. Judge the result on the model.

| Control | What it does |
| --- | --- |
| Diameter | Changes the size of the whole artwork square, including transparent margins. Try **400** for a smaller patch with the same center. |
| Horizontal and vertical offsets | Move the logo in texture pixels. Start at zero and change one axis at a time. The vertical axis wraps. |
| Create or update soldier child | Applies the patch to a child of the chosen Blueprint. Turn this off for texture and material only. Existing soldiers using that material will still see changes. |
| Open preview after saving | Opens the generated soldier, or the material if you skipped the soldier. Turn it off to select the output in the Content Browser instead. |

## Will my custom soldier work?

Select its Blueprint and run **Tools → Check Soldier Compatibility**. This check doesn't write any assets. The picker accepts Blueprints from any faction or mod. The builder looks for three things before it writes a patch.

- The Blueprint inherits from `SQSoldier`.
- Its third-person mesh has a skeletal mesh assigned.
- Exactly one material slot uses `M_Master_Patch` or a material instance derived from it.

The builder follows material parents and checks Blueprint overrides. It doesn't rely on slot names or a fixed index. In testing, the US Army Rifleman used slot 4, the Marine used slot 3, and the Insurgent used a material instance in slot 5.

If you're bringing your own mesh, give it a UV-mapped patch section and assign the native patch material to that section. The plugin can't add geometry or unwrap the mesh. If it finds multiple matching slots, it stops so you can resolve the ambiguity. A successful check confirms the material setup. You still need to inspect the artwork on the uniform.

Choosing a Blueprint from another mod introduces a dependency on that mod. Make sure it's available wherever you plan to use the soldier.

## What gets saved?

For a logo called `T_Fox` and the default US Rifleman, the builder keeps the original 2.1 names so existing references still work.

| Asset | Purpose |
| --- | --- |
| `T_Fox_ClanUV` | The 1024 × 1024 sleeve texture. |
| `MI_Fox_Patch` | A material instance that overrides `ClanTexture` and inherits the other settings from the selected patch material. |
| `BP_Fox_PatchRifleman` | An optional soldier child with both the base patch material and mesh slot assigned. |

Other soldiers get their own names with a short identifier derived from the Blueprint path. Their child Blueprints end in `_PatchSoldier`. Fit settings live on each generated material. The last target for each logo is remembered locally under `Saved/SquadPatchBuilder`.

Reimport the original artwork and rebuild each target you want to update. Avoid moving or renaming source and generated assets independently. The builder checks ownership before overwriting outputs, but it saves files individually. Keep backups or use source control.

## Taking it into a match

Reference the generated soldier from a role used by your faction setup and layer. Cook and test the mod as usual. Players only need the finished mod. Keep this editor plugin out of your Workshop payload.

The builder doesn't assign patches by player ID, grant inventory items or change vanilla servers. Test respawns, different distances, spectator views and a second client before shipping. Multiplayer visibility and account cosmetic overrides haven't been verified.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| No Patch Builder commands | Check the folder layout and **Edit → Plugins**. Restart and search Output Log for `[Patch Builder] 2.2.0 startup registration complete`. |
| Texture rejected | Save one square Texture2D inside your mod. Check sRGB, alpha and virtual texture settings. |
| Protected asset or name collision | Use a distinct source name. `Fox` and `T_Fox` produce the same base name. |
| Wrong soldier or missing target | Use **Choose Soldier and Build...** to pick the intended Blueprint again. |
| Patch clips or looks stretched | Reduce the diameter, adjust the offsets and inspect the mesh UVs. |
| Build stopped partway through | Check Output Log, pending edits and source control. Earlier saves may have succeeded. |

To uninstall, close the editor and move the plugin folder outside `Squad/Plugins`. Your generated assets remain in your mod.

If you [open an issue](https://github.com/cornierduke/SquadPatchBuilder/issues), include the SDK version, soldier Blueprint name, steps to reproduce and relevant Patch Builder log lines. Remove private paths, identifiers and credentials first.

## Testing and source

We built patches for the US Army, USMC and Insurgent Riflemen and a custom soldier child. We resized the Marine's patch, checked that the other outputs stayed unchanged, and verified all four builds after restarting the SDK. A non-soldier Blueprint was rejected before any assets were written.

The editor scripts live in `Content/Python`. Startup runs `init_unreal.py`, the picker and soldier checks live in `spb_editor.py`, and `spb_core.py` builds and verifies the texture and material.

## License

The plugin code and documentation are available under the [MIT License](LICENSE). Squad SDK assets and imported artwork remain subject to their own licenses. This independent community project is unaffiliated with Offworld Industries.
