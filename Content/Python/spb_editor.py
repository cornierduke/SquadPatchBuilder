"""Squad Patch Builder 2.2 editor commands. Loaded by init_unreal.py."""
import builtins
from pathlib import Path
import runpy
import json
import re
import zlib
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
    if not hasattr(builtins, "_spb_fit_class22"):
        @ue.uclass()
        class SquadBadgeFitOptions22(ue.Object):
            diameter = ue.uproperty(int, meta=dict(Category="Fit", DisplayName="Diameter (pixels)",
                ClampMin="1", ClampMax="1024", UIMin="256", UIMax="520",
                ToolTip="472 fits the tested US sleeve. Larger sizes can overlap the cuff."))
            horizontal = ue.uproperty(int, meta=dict(Category="Fit", DisplayName="Horizontal offset",
                ToolTip="Offset in atlas pixels from the default center. Start at zero."))
            vertical = ue.uproperty(int, meta=dict(Category="Fit", DisplayName="Vertical offset",
                ToolTip="Offset in atlas pixels from the default center. Start at zero."))
            soldier = ue.uproperty(bool, meta=dict(Category="Output", DisplayName="Create or update soldier child",
                ToolTip="Creates a dedicated child Blueprint beside the source and applies the patch."))
            open_preview = ue.uproperty(bool, meta=dict(Category="Output", DisplayName="Open preview after saving",
                ToolTip="Opens the generated soldier or the material when soldier generation is off."))
        builtins._spb_fit_class22 = SquadBadgeFitOptions22
    return builtins._spb_fit_class22


TARGET = "SquadPatchBuilder.Target"
PREFS = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "SquadPatchBuilder"


def picker_class():
    if not hasattr(builtins, "_spb_picker22"):
        @ue.uclass()
        class SquadPatchTarget22(ue.Object):
            target = ue.uproperty(ue.Blueprint, meta=dict(Category="Soldier", DisplayName="Target Blueprint",
                ToolTip="Choose a saved Squad soldier Blueprint. Compatibility is checked before building."))
        builtins._spb_picker22 = SquadPatchTarget22
    return builtins._spb_picker22


def support(material, master):
    """Follow the actual effective material, including nested instances."""
    visited = set()
    while isinstance(material, ue.MaterialInstance):
        key = material.get_path_name()
        if key in visited:
            return False
        visited.add(key)
        material = material.get_editor_property("parent")
    return material == master


def detect(target):
    _, master = core["check_editor"]()
    need(isinstance(target, ue.Blueprint), "Pick a Blueprint asset, not a mesh or material.")
    key = path_of(target)
    need(assets.does_asset_exist(key) and not key.startswith("/Engine/Transient"),
         "Save the target Blueprint first.")
    cls = target.generated_class()
    need(cls and ue.MathLibrary.class_is_child_of(cls, ue.SQSoldier.static_class()),
         target.get_name() + " is not an SQSoldier Blueprint. Choose a soldier child.")
    obj = ue.get_default_object(cls)
    mesh = obj.mesh
    need(mesh and mesh.get_skeletal_mesh_asset(), "Missing third-person skeletal mesh.")
    materials = mesh.get_materials()
    matches = [(idx, mat) for idx, mat in enumerate(materials) if mat and support(mat, master)]
    need(matches, "No M_Master_Patch material or child instance on the third-person mesh. "
         "Assign the native patch material to a UV-mapped sleeve section first.")
    need(len(matches) == 1, "Multiple native patch slots " + str([i for i, _ in matches]) +
         ". Cannot safely select one. Resolve the ambiguity on your own Blueprint.")
    slot, parent = matches[0]
    dirty = {pkg.get_name() for pkg in ue.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    need(not dirty.intersection((key, path_of(parent), path_of(mesh.get_skeletal_mesh_asset()))),
         "Save the target, its mesh and patch material before continuing.")
    return slot, parent


def report(target, slot, parent):
    return (target.get_name() + " | slot " + str(slot) + " | " + parent.get_name())


def suffix_for(key):
    if key == SOLDIER:
        return ""  # Retain all existing 2.1 paths.
    label = re.sub(r"[^A-Za-z0-9_]", "_", key.split("/")[-1].removeprefix("BP_Soldier_"))[:32]
    return "_%s_%08x" % (label, zlib.crc32(key.encode()))


def inspect(source, target, soldier=True):
    slot, parent = detect(target)
    key = path_of(target)
    suffix = suffix_for(key)
    job = core["plan"](source, parent, suffix)
    _, paths, existing = job
    folder, name = paths[1].rsplit("/", 1)
    dest = folder + "/BP_" + name.removeprefix("MI_") + ("Soldier" if suffix else "Rifleman")
    need(dest != key, "Cannot use a generated child as its own parent.")
    for asset in existing:
        if asset:
            check_target(asset, key)
    child = None
    if soldier:
        dirty = {pkg.get_name() for pkg in ue.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
        need(dest not in dirty, "Save or revert changes to " + dest)
        if assets.does_asset_exist(dest):
            child = ue.load_asset(dest)
            need(isinstance(child, ue.Blueprint) and path_of(child) == dest and
                 assets.get_metadata_tag(child, TAG) == path_of(source), "Protected asset " + dest)
            check_target(child, key)
            parent_tag = assets.find_asset_data(dest).get_tag_value("ParentClass") or ""
            expected = target.generated_class().get_path_name()
            need(parent_tag == expected or parent_tag.endswith("'" + expected + "'"),
                 "Generated Blueprint has a different parent. Inspect " + dest)
        else:
            file = Path(ue.SystemLibrary.get_system_path(source)).with_name(dest.split("/")[-1]+".uasset")
            need(not file.exists(), "Unregistered file at " + dest)
    return job, dest, child, slot, parent


def check_target(asset, key):
    stored = assets.get_metadata_tag(asset, TARGET)
    need((stored or SOLDIER) == key, "Different soldier owns " + path_of(asset))


def check_soldier(child, material, slot):
    obj = ue.get_default_object(child.generated_class())
    need(obj.base_patch_material == material and obj.mesh.get_material(slot) == material,
         "Soldier material check failed on " + path_of(child))


def apply_soldier(source, target, material, dest, child, slot):
    lib = ue.BlueprintEditorLibrary
    if not child:
        child = lib.create_blueprint_asset_with_parent(dest, target.generated_class())
        need(child and path_of(child) == dest, "Could not create " + dest)
        assets.set_metadata_tag(child, TAG, path_of(source))
        assets.set_metadata_tag(child, TARGET, path_of(target))
    obj = ue.get_default_object(child.generated_class())
    if obj.base_patch_material != material or obj.mesh.get_material(slot) != material:
        child.modify()
        obj.modify()
        obj.mesh.modify()
        obj.set_editor_property("base_patch_material", material)
        overrides = list(obj.mesh.get_editor_property("override_materials"))
        overrides.extend([None] * max(0, slot + 1 - len(overrides)))
        overrides[slot] = material
        obj.mesh.set_editor_property("override_materials", overrides)
        lib.compile_blueprint(child)
    check_soldier(child, material, slot)
    need(assets.save_loaded_asset(child, False), "Failed to save " + dest)
    return child


def preference(source):
    return PREFS / ("%08x.json" % zlib.crc32(path_of(source).encode()))


def remember(source, target):
    try:
        PREFS.mkdir(parents=True, exist_ok=True)
        preference(source).write_text(json.dumps([path_of(source), path_of(target)]), encoding="utf8")
    except OSError as err:
        ue.log_warning("Could not remember patch target: " + str(err))


def last(source):
    try:
        key, target = json.loads(preference(source).read_text(encoding="utf8"))
        if key == path_of(source) and isinstance(target, str):
            return target
    except (OSError, ValueError, TypeError):
        pass
    return SOLDIER


def options(source, target):
    instance = inspect(source, target, False)[0][2][1]
    data = assets.get_metadata_tag(instance, FIT) if instance else ""
    return json.loads(data) if data else [472, 0, 0, True, True]


def verify(source, target, soldier):
    job, dest, child, slot, parent = inspect(source, target, soldier)
    core["verify"]([source], parent_override=parent, suffix=suffix_for(path_of(target)))
    if soldier:
        need(child, "Missing soldier " + dest)
        check_soldier(child, job[2][1], slot)
    return report(target, slot, parent)


def build(source, target, values, remember_target=True):
    d, h, v, soldier, preview = values
    world, _ = core["check_editor"]()
    job, dest, child, slot, parent = inspect(source, target, soldier)
    rows = core["layout"](dict(diameter=d, x=296 + h - d//2, y=-7 + v - d//2))
    material = core["generate"](world, parent, job, rows, {TARGET: path_of(target)})
    result = apply_soldier(source, target, material, dest, child, slot) if soldier else material
    assets.set_metadata_tag(material, FIT, json.dumps(values))
    need(assets.save_loaded_asset(material, False), "Could not save fit settings.")
    summary = verify(source, target, soldier)
    ue.log("[Patch Builder] Verified " + summary + " -> " + path_of(result))
    if remember_target:
        remember(source, target)
    if preview:
        ue.get_editor_subsystem(ue.AssetEditorSubsystem).open_editor_for_assets([result])
    return result


def dialog(title, obj):
    ui = ue.EditorDialogLibraryObjectDetailsViewOptions()
    ui.allow_search = False
    ui.show_object_name = False
    ui.min_width = 620
    ui.min_height = 260
    return ue.EditorDialog.show_object_details_view(title, obj, ui)


def selection(choices):
    need(len(choices) in (1, 2), "Select a logo, optionally with one soldier Blueprint.")
    if len(choices) == 2:
        textures = [x for x in choices if isinstance(x, ue.Texture2D)]
        soldiers = [x for x in choices if isinstance(x, ue.Blueprint)]
        need(textures and soldiers, "Select one logo and one Blueprint.")
        obj, target = textures[0], soldiers[0]
    else:
        obj, target = choices[0], None
    key = assets.get_metadata_tag(obj, TAG)
    source = ue.load_asset(key) if key else obj
    need(isinstance(source, ue.Texture2D), "Select a saved logo or a generated output.")
    if target is None:
        link = (assets.get_metadata_tag(obj, TARGET) or SOLDIER) if key else last(source)
        target = ue.load_asset(link) if assets.does_asset_exist(link) else None
    return source, target


def action(mode="fit"):
    try:
        choices = ue.EditorUtilityLibrary.get_selected_assets()
        if mode == "check":
            need(len(choices) == 1, "Select one soldier Blueprint.")
            target = choices[0]
            text = report(target, *detect(target))
            ue.EditorDialog.show_message("Native patch slot found", text +
                "\n\nCheck sleeve UVs and placement visually before shipping.", ue.AppMsgType.OK)
            return
        source, target = selection(choices)
        if mode == "pick":
            picker = picker_class()()
            picker.set_editor_property("target", target)
            if not dialog("Select soldier | " + source.get_name(), picker):
                return
            target = picker.get_editor_property("target")
        need(target, "Target unavailable. Use Choose Soldier and Build... to select a Blueprint.")
        slot, parent = detect(target)
        values = options(source, target)
        if mode == "verify":
            data = inspect(source, target, False)[0][2][1]
            check_child = values[3] and bool(data and assets.get_metadata_tag(data, FIT))
            note = verify(source, target, check_child)
            ue.EditorDialog.show_message("Patch Builder", note + ("\nVerified material and soldier."
                if check_child else "\nVerified material only."), ue.AppMsgType.OK)
            return
        if mode in ("pick", "fit"):
            obj = settings_class()()
            keys = ("diameter", "horizontal", "vertical", "soldier", "open_preview")
            for key, value in zip(keys, values):
                obj.set_editor_property(key, value)
            if not dialog("Build | " + report(target, slot, parent), obj):
                return
            values = [obj.get_editor_property(k) for k in keys]
        result = build(source, target, values)
        if not values[4]:
            assets.sync_browser_to_objects([path_of(result)])
    except Exception as error:
        ue.EditorDialog.show_message("Patch Builder", str(error) +
            "\nSee Output Log. Earlier saves may have succeeded.", ue.AppMsgType.OK)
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
    picker_class()
    builtins._spb_dispatch = dispatch
    for path in MENUS:
        menu = menus.find_menu(path) or menus.extend_menu(path)
        menus.remove_section(path, OWNER)
        menu.add_section(OWNER, "Patch Builder")
        for mode, label, tip in (
            ("pick", "Choose Soldier and Build...", "Select a soldier Blueprint, check its patch slot and adjust fit."),
            ("fit", "Build or Adjust Patch...", "Adjust the current soldier and logo combination."),
            ("quick", "Quick Build Patch", "Save immediately with the last fit or default size of 472."),
            ("check", "Check Soldier Compatibility", "Select one Blueprint to inspect its native patch slot without saving."),
            ("verify", "Verify Patch", "Check the selected patch without changing anything.")):
            if mode == "check" and path != MENUS[0]:
                continue
            entry = ue.ToolMenuEntry(name=OWNER+mode, type=ue.MultiBlockType.MENU_ENTRY)
            entry.set_label(label)
            entry.set_tool_tip(tip)
            entry.set_string_command(ue.ToolMenuStringCommandType.PYTHON, "",
                "import builtins; builtins._spb_dispatch(" + repr(mode) + ")")
            menu.add_menu_entry(OWNER, entry)
    menus.refresh_all_widgets()
    ue.log("[Patch Builder] Ready. Select a mod texture, then open Tools > Choose Soldier and Build...")


if __name__ == "__main__":
    install()
