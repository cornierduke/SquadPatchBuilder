"""Squad Patch Builder 2.1 editor commands. Loaded by init_unreal.py."""
import builtins
from pathlib import Path
import runpy
import json
import unreal as ue

core = runpy.run_path(str(Path(__file__).with_name("spb_core.py")))
assets = ue.EditorAssetLibrary
need = core["require"]
path_of = core["package"]
TAG = core["TAG"]
FIT = "SquadPatchBuilder.Fit"
OWNER = "SquadPatchBuilder2"
SOLDIER = "/Game/Blueprints/Soldiers/USA/BP_Soldier_USA_Rifleman1"
MENUS = ("LevelEditor.MainMenu.Tools", "ContentBrowser.AssetContextMenu.Texture2D")


def settings_class():
    if not hasattr(builtins, "_spb_fit_class"):
        @ue.uclass()
        class SquadBadgeFitOptions(ue.Object):
            diameter = ue.uproperty(int, meta=dict(Category="Fit", DisplayName="Diameter (pixels)",
                ClampMin="1", ClampMax="1024", UIMin="256", UIMax="520",
                ToolTip="472 fits the tested US sleeve. Larger sizes can overlap the cuff."))
            horizontal = ue.uproperty(int, meta=dict(Category="Fit", DisplayName="Horizontal offset",
                ToolTip="Offset in atlas pixels from the default center. Start at zero."))
            vertical = ue.uproperty(int, meta=dict(Category="Fit", DisplayName="Vertical offset",
                ToolTip="Offset in atlas pixels from the default center. Start at zero."))
            soldier = ue.uproperty(bool, meta=dict(Category="Output", DisplayName="Create or update US Rifleman",
                ToolTip="Creates a dedicated child Blueprint beside the source and applies the patch."))
            open_preview = ue.uproperty(bool, meta=dict(Category="Output", DisplayName="Open preview after saving",
                ToolTip="Opens the generated soldier or the material when soldier generation is off."))
        builtins._spb_fit_class = SquadBadgeFitOptions
    return builtins._spb_fit_class


def selected():
    choices = ue.EditorUtilityLibrary.get_selected_assets()
    need(len(choices) == 1, "Select one saved logo texture in your mod, then try again.")
    obj = choices[0]
    key = assets.get_metadata_tag(obj, TAG)
    if key:
        obj = ue.load_asset(key)
    need(isinstance(obj, ue.Texture2D), "Select a logo texture or a Patch Builder output.")
    return obj


def inspect(source, soldier=True):
    _, parent = core["check_editor"]()
    _, paths, existing = core["plan"](source, parent)
    folder, name = paths[1].rsplit("/", 1)
    dest = folder + "/BP_" + name[3:-6] + "_PatchRifleman"
    bp = None
    slot = None
    if soldier:
        dirty = [p.get_name() for p in ue.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
        need(dest not in dirty, "Save or revert your pending changes to " + dest)
        if assets.does_asset_exist(dest):
            bp = ue.load_asset(dest)
            need(isinstance(bp, ue.Blueprint) and path_of(bp) == dest and
                 assets.get_metadata_tag(bp, TAG) == path_of(source),
                 "Protected existing asset " + dest)
        else:
            file = Path(ue.SystemLibrary.get_system_path(source)).with_name(dest.split("/")[-1]+".uasset")
            need(not file.exists(), "Unregistered file at " + dest)
        template = ue.get_default_object(assets.load_blueprint_class(SOLDIER))
        slots = [idx for idx, mat in enumerate(template.mesh.get_materials()) if mat == parent]
        need(len(slots) == 1, "Expected one native patch slot on the US Rifleman.")
        slot = slots[0]
        if bp:
            need(isinstance(ue.get_default_object(assets.load_blueprint_class(dest)),type(template)),
                 "Generated Blueprint has been reparented. Inspect " + dest)
    return existing, dest, bp, slot


def apply_soldier(source, material, dest, bp, slot):
    lib = ue.BlueprintEditorLibrary
    if not bp:
        bp = lib.create_blueprint_asset_with_parent(dest, assets.load_blueprint_class(SOLDIER))
        need(bp and path_of(bp) == dest, "Could not create " + dest)
        assets.set_metadata_tag(bp, TAG, path_of(source))
    default = ue.get_default_object(bp.generated_class())
    if default.base_patch_material != material or default.mesh.get_material(slot) != material:
        bp.modify()
        default.modify()
        default.mesh.modify()
        default.set_editor_property("base_patch_material", material)
        overrides = list(default.mesh.get_editor_property("override_materials"))
        overrides.extend([None] * max(0, slot + 1 - len(overrides)))
        overrides[slot] = material
        default.mesh.set_editor_property("override_materials", overrides)
        lib.compile_blueprint(bp)
    check_soldier(bp, material, slot)
    need(assets.save_loaded_asset(bp, False), "Failed to save " + dest)
    return bp


def check_soldier(bp, material, slot):
    default = ue.get_default_object(bp.generated_class())
    need(default.base_patch_material == material and default.mesh.get_material(slot) == material,
         "Soldier patch did not persist after compilation. Check " + path_of(bp))


def build(source, fit, soldier=True, open_preview=False):
    existing, dest, bp, slot = inspect(source, soldier)
    d, h, v = fit
    settings = dict(diameter=d, x=296 + h - d//2, y=-7 + v - d//2)
    material = core["build"]([source], settings, rebuild=True)[0]
    core["verify"]([source])
    target = apply_soldier(source, material, dest, bp, slot) if soldier else material
    assets.set_metadata_tag(material, FIT, json.dumps([d, h, v, soldier, open_preview]))
    need(assets.save_loaded_asset(material, False), "Could not save fit settings.")
    ue.log("[Patch Builder] Verified " + path_of(target))
    if open_preview:
        ue.get_editor_subsystem(ue.AssetEditorSubsystem).open_editor_for_assets([target])
    return target


def options(source):
    existing = inspect(source, False)[0]
    data = assets.get_metadata_tag(existing[1], FIT) if existing[1] else ""
    return json.loads(data) if data else [472, 0, 0, True, True]


def action(mode="fit"):
    try:
        source = selected()
        if mode == "verify":
            core["verify"]([source])
            existing, dest, bp, slot = inspect(source, options(source)[3])
            text = "Verified atlas and material."
            if options(source)[3] and bp:
                check_soldier(bp, existing[1], slot)
                text += " Verified both soldier bindings."
            elif assets.get_metadata_tag(existing[1], FIT) and options(source)[3]:
                raise ValueError("Missing soldier " + dest)
            ue.EditorDialog.show_message("Patch Builder", text, ue.AppMsgType.OK)
            return
        values = options(source)
        if mode == "fit":
            obj = settings_class()()
            keys = ("diameter", "horizontal", "vertical", "soldier", "open_preview")
            for key, value in zip(keys, values):
                obj.set_editor_property(key, value)
            ui = ue.EditorDialogLibraryObjectDetailsViewOptions()
            ui.allow_search = False
            ui.show_object_name = False
            ui.min_width = 500
            ui.min_height = 270
            if not ue.EditorDialog.show_object_details_view("Build and save patch | " + source.get_name(), obj, ui):
                return
            values = [obj.get_editor_property(k) for k in keys]
        target = build(source, values[:3], *values[3:])
        if not values[4]:
            assets.sync_browser_to_objects([path_of(target)])
            ue.log("[Patch Builder] Saved " + path_of(target))
    except Exception as error:
        ue.EditorDialog.show_message("Patch Builder", str(error) + "\nSee Output Log. Some assets may already be saved.", ue.AppMsgType.OK)
        raise


def dispatch(mode):
    # Run after the menu closes, outside any unattended Python command scope.
    def next_frame(dt):
        ue.unregister_slate_post_tick_callback(handle)
        action(mode)
    handle = ue.register_slate_post_tick_callback(next_frame)


def install():
    menus = ue.ToolMenus.get()
    settings_class()
    builtins._spb_dispatch = dispatch
    for path in MENUS:
        menu = menus.find_menu(path) or menus.extend_menu(path)
        menus.remove_section(path, OWNER)
        menu.add_section(OWNER, "Patch Builder")
        for mode, label, tip in (
            ("fit", "Build or Adjust Patch...", "Choose a fit, save assets and optionally open a US Rifleman."),
            ("quick", "Quick Build Patch", "Save immediately with the last fit or default size of 472."),
            ("verify", "Verify Patch", "Check the selected patch without changing anything.")):
            entry = ue.ToolMenuEntry(name=OWNER+mode, type=ue.MultiBlockType.MENU_ENTRY)
            entry.set_label(label)
            entry.set_tool_tip(tip)
            entry.set_string_command(ue.ToolMenuStringCommandType.PYTHON, "",
                "import builtins; builtins._spb_dispatch(" + repr(mode) + ")")
            menu.add_menu_entry(OWNER, entry)
    menus.refresh_all_widgets()
    ue.log("[Patch Builder] Ready. Select a mod texture, then open Tools > Build or Adjust Patch...")


if __name__ == "__main__":
    install()
