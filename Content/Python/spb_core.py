"""Squad Patch Builder 1.0 | Select a saved mod Texture2D and execute this file in Unreal."""
import json
from pathlib import Path
import re

import unreal as ue

ASSETS = ue.EditorAssetLibrary
MAT = ue.MaterialEditingLibrary
RENDER = ue.RenderingLibrary
MASTER = "/Game/Art/Soldier2/Patches/M_Master_Patch"
TAG = "SquadPatchBuilder.Source"
SIZE = 1024
DEFAULT = {"diameter": 472, "x": 60, "y": -243}
PREFIX = "[Squad Patch Builder] "


def require(condition, message):
    if not condition:
        raise ValueError(message)


def layout(settings):
    """Pixel coordinates on the native US sleeve. Only the vertical axis wraps."""
    require(isinstance(settings, dict) and set(settings) <= set(DEFAULT),
            "Use only diameter, x and y in patch.json.")
    options = dict(DEFAULT, **settings)
    d, x, y = (options[k] for k in ("diameter", "x", "y"))
    require(all(type(n) is int for n in (d, x, y)), "Use whole pixel values.")
    require(0 < d <= SIZE and 0 <= x <= SIZE - d, "Patch exceeds the atlas width.")
    y %= SIZE
    return [(x, row, d) for row in (y - SIZE, y) if row + d > 0]


def package(asset):
    return asset.get_path_name().split(".")[0]


def check_editor():
    editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    require(editor.get_editor_world() and not editor.get_game_world(),
            "Stop Play or Simulate and open an editor level.")
    parent = ue.load_asset(MASTER)
    require(parent and "ClanTexture" in map(str, MAT.get_texture_parameter_names(parent)),
            "This SDK does not expose ClanTexture on " + MASTER)
    return editor.get_editor_world(), parent


def plan(source, parent):
    require(isinstance(source, ue.Texture2D), "Select a Texture2D in the Content Browser.")
    key = package(source)
    require(not ASSETS.get_metadata_tag(source, TAG), "Select original artwork, not an atlas.")
    file = Path(ue.SystemLibrary.get_system_path(source)).resolve()
    mods = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_plugins_dir()),
                "Mods").resolve()
    mount = key.split("/")[1]
    root = mods / mount / "Content"
    require(re.fullmatch(r"[A-Za-z0-9_-]+", mount) and root.resolve().is_relative_to(mods)
            and file.is_relative_to(root.resolve()) and file.is_file(),
            "Import and save the source under your Squad plugin in Plugins/Mods.")
    require(source.blueprint_get_size_x() == source.blueprint_get_size_y(),
            "Use square artwork. Pad a rectangular logo with transparency first.")
    require(source.get_editor_property("srgb") and
            not source.get_editor_property("virtual_texture_streaming") and
            not source.get_editor_property("compression_no_alpha"),
            "Use sRGB, disable virtual texture streaming and preserve alpha on the source.")
    folder, name = key.rsplit("/", 1)
    stem = name.removeprefix("T_")
    require(re.fullmatch(r"[A-Za-z0-9_]+", stem), "Use letters, digits and underscores.")
    paths = (folder + "/T_" + stem + "_ClanUV", folder + "/MI_" + stem + "_Patch")
    dirty = {p.get_name() for p in ue.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    require(not dirty.intersection((key, *paths)), "Save pending edits first for " + key)
    existing = []
    for path, cls in zip(paths, (ue.Texture2D, ue.MaterialInstanceConstant)):
        obj = ue.load_asset(path) if ASSETS.does_asset_exist(path) else None
        if obj:
            require(package(obj) == path and isinstance(obj, cls) and
                    ASSETS.get_metadata_tag(obj, TAG) == key,
                    "Protected existing asset " + path + ". Choose a new source name.")
        else:
            require(not ASSETS.does_asset_exist(path) and
                    not (file.parent / (path.rsplit("/", 1)[1] + ".uasset")).exists(),
                    "Unresolved file at " + path)
        existing.append(obj)
    if existing[1]:
        require(existing[1].get_editor_property("parent") == parent,
                "Material parent has changed. Review " + paths[1])
    return source, paths, existing


def bake(world, source, rows, atlas):
    rt = RENDER.create_render_target2d(world, SIZE, SIZE,
        ue.TextureRenderTargetFormat.RTF_RGBA8_SRGB, ue.LinearColor(0, 0, 0, 0))
    require(rt, "Could not allocate render target. Use a graphics-enabled editor.")
    try:
        RENDER.clear_render_target2d(world, rt, ue.LinearColor(0, 0, 0, 0))
        canvas, _, context = RENDER.begin_draw_canvas_to_render_target(world, rt)
        try:
            v = ue.Vector2D
            for x, y, d in rows:
                canvas.draw_texture(source, v(x, y), v(d, d), v(0, 0), v(1, 1),
                                    ue.LinearColor(1, 1, 1, 1), ue.BlendMode.BLEND_OPAQUE)
        finally:
            RENDER.end_draw_canvas_to_render_target(world, context)
        RENDER.convert_render_target_to_texture2d_editor_only(world, rt, atlas)
        atlas.set_editor_property("srgb", True)
        require(atlas.blueprint_get_size_x() == atlas.blueprint_get_size_y() == SIZE,
                "Atlas conversion failed.")
    finally:
        RENDER.release_render_target2d(rt)


def generate(world, parent, job, rows):
    source, paths, (atlas, instance) = job
    tools = ue.AssetToolsHelpers.get_asset_tools()

    def create(path, cls, factory):
        folder, name = path.rsplit("/", 1)
        obj = tools.create_asset(name, folder, cls, factory)
        require(obj and package(obj) == path, "Could not create " + path)
        ASSETS.set_metadata_tag(obj, TAG, package(source))
        return obj

    def save(asset):
        require(ASSETS.save_loaded_asset(asset, False), "Failed to save " + package(asset))

    if not atlas:
        atlas = create(paths[0], ue.Texture2D, ue.Texture2DFactoryNew())
    bake(world, source, rows, atlas)
    save(atlas)
    if not instance:
        instance = create(paths[1], ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
        MAT.set_material_instance_parent(instance, parent)
    # SDK 10.7 can return False on a successful assignment. Verify by reading back.
    MAT.set_material_instance_texture_parameter_value(instance, "ClanTexture", atlas)
    MAT.update_material_instance(instance)
    require(MAT.get_material_instance_texture_parameter_value(instance, "ClanTexture") == atlas,
            "Material verification failed.")
    save(instance)
    ue.log(PREFIX + "Saved " + " and ".join(paths))
    return instance


def build(sources, settings=None, *, rebuild=False, interactive=False, dry_run=False):
    """Call from editor Python. Replacing this tool's outputs requires explicit consent."""
    world, parent = check_editor()
    rows = layout({} if settings is None else settings)
    jobs = [plan(source, parent) for source in sources]
    require(jobs, "Select one or more saved logo textures in the Content Browser.")
    paths = [path for _, pair, _ in jobs for path in pair]
    require(len(set(path.lower() for path in paths)) == len(paths), "Duplicate output names.")
    summary = "\n".join(("Update " if obj else "Create ") + path
                        for _, pair, objects in jobs for path, obj in zip(pair, objects))
    ue.log(PREFIX + str(rows) + "\n" + summary)
    if dry_run:
        return paths
    if interactive:
        answer = ue.EditorDialog.show_message("Squad Patch Builder", summary + "\n\nSave these assets?",
                                               ue.AppMsgType.YES_NO, ue.AppReturnType.NO)
        if answer != ue.AppReturnType.YES:
            return []
    else:
        require(rebuild or not any(any(job[2]) for job in jobs), "Pass rebuild=True to update.")
    return [generate(world, parent, job, rows) for job in jobs]


def verify(sources):
    """Read-only check of previously generated pairs. Does not check the soldier mesh."""
    _, parent = check_editor()
    verified = []
    for source in sources:
        _, paths, (atlas, instance) = plan(source, parent)
        require(atlas and instance, "Missing output for " + package(source))
        require(atlas.blueprint_get_size_x() == atlas.blueprint_get_size_y() == SIZE
                and atlas.get_editor_property("srgb"), "Check dimensions and sRGB on " + paths[0])
        require(MAT.get_material_instance_texture_parameter_value(instance, "ClanTexture") == atlas,
                "Unexpected ClanTexture on " + paths[1])
        verified.append(paths[1])
        ue.log(PREFIX + "Verified " + paths[1])
    require(verified, "Select original logo textures first.")
    return verified


def main():
    try:
        config = Path(__file__).with_name("patch.json") if "__file__" in globals() else None
        settings = json.loads(config.read_text(encoding="utf-8-sig")) if config and config.exists() else {}
        result = build(ue.EditorUtilityLibrary.get_selected_assets(), settings, interactive=True)
        if result:
            ASSETS.sync_browser_to_objects([package(obj) for obj in result])
            ue.EditorDialog.show_message("Squad Patch Builder", "Saved and selected " +
                str(len(result)) + " patch material(s). Check the sleeve on your soldier.",
                ue.AppMsgType.OK)
    except Exception as error:
        ue.EditorDialog.show_message("Squad Patch Builder", str(error) +
            "\nSee the Output Log for details. Earlier saves may have succeeded.", ue.AppMsgType.OK)
        raise


if __name__ == "__main__":
    main()
