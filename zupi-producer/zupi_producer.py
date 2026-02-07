import os
import re
import json
import argparse
from datetime import datetime
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def read_yaml(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def build_prompt(style_lock: str, character: dict, world: dict, body: str) -> str:
    zupi = character.get("name", "Zupi")
    plush = character.get("props", {}).get("plush_name", "small blue plush animal")
    setting = world.get("setting", "calm sunny farm")

    header = style_lock.strip()
    context = (
        "\n\nCONTEXT:\n"
        f"Main character: {zupi}, {character.get('species', 'cute child character')} with {character.get('eyes', 'big eyes')}.\n"
        f"Companion: {plush}.\n"
        f"Setting: {setting}. Background elements: {', '.join(world.get('elements', []))}.\n"
        f"Lighting: {world.get('lighting', 'soft daylight')}.\n"
    )
    return f"{header}{context}\nSCENE:\n{body.strip()}\n"


def generate_episode(template_path: str, out_dir: str, episode_override: str | None = None) -> str:
    style_lock = read_text(os.path.join(ROOT, "bible", "style_lock.txt"))
    character = read_yaml(os.path.join(ROOT, "bible", "character.yaml"))
    world = read_yaml(os.path.join(ROOT, "bible", "world.yaml"))
    rules = read_yaml(os.path.join(ROOT, "bible", "animation_rules.yaml"))

    template = read_yaml(template_path)
    episode_title = episode_override or template.get("episode_title", "zupi_episode")
    slug = slugify(episode_title)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    episode_folder = os.path.join(out_dir, f"{slug}_{stamp}")
    ensure_dir(episode_folder)

    snaps_dir = os.path.join(episode_folder, "snapshots_prompts")
    anim_dir = os.path.join(episode_folder, "animation_prompts")
    ensure_dir(snaps_dir)
    ensure_dir(anim_dir)

    storyboard = []
    for shot in template.get("shots", []):
        sid = int(shot["id"])
        name = shot["name"]
        duration = int(shot.get("duration", rules.get("timing", {}).get("default_seconds", 5)))

        img_body = shot["image_prompt"]
        vid_body = shot["video_prompt"]

        img_full = build_prompt(style_lock, character, world, img_body)
        vid_full = build_prompt(style_lock, character, world, vid_body)
        vid_full += (
            "\nVEO ANIMATION SPECS:\n"
            f"- Duration: {duration} seconds\n"
            f"- Camera: {rules.get('global', {}).get('camera', 'fixed')}\n"
            f"- Motion: {rules.get('global', {}).get('motion', 'soft')}\n"
            f"- Exaggeration: {rules.get('global', {}).get('exaggeration', 'medium')}\n"
        )

        img_file = os.path.join(snaps_dir, f"{sid:02d}_{name}.txt")
        vid_file = os.path.join(anim_dir, f"{sid:02d}_{name}.txt")

        with open(img_file, "w", encoding="utf-8") as f:
            f.write(img_full)
        with open(vid_file, "w", encoding="utf-8") as f:
            f.write(vid_full)

        storyboard.append({
            "id": sid,
            "name": name,
            "duration": duration,
            "image_prompt_file": os.path.relpath(img_file, episode_folder),
            "video_prompt_file": os.path.relpath(vid_file, episode_folder),
        })

    meta = {
        "episode_title": episode_title,
        "template_name": template.get("template_name"),
        "format": template.get("format"),
        "created_at": stamp,
        "storyboard": storyboard,
        "notes": {
            "how_to_use": [
                "1) Use snapshot prompts to generate key images.",
                "2) Use animation prompts (Veo 3) to animate each shot.",
                "3) Export clips with matching durations.",
                "4) (Optional) join clips with FFmpeg later."
            ]
        }
    }

    with open(os.path.join(episode_folder, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    ffmpeg_script = os.path.join(episode_folder, "join_clips.sh")
    with open(ffmpeg_script, "w", encoding="utf-8") as f:
        f.write("#!/usr/bin/env bash\n")
        f.write("# After generating clips, name them: 01_discover.mp4, 02_idea.mp4, ... inside ./clips\n")
        f.write("set -e\n")
        f.write("mkdir -p final\n")
        f.write("cat > clips_list.txt << 'EOF'\n")
        for shot in storyboard:
            f.write(f"file 'clips/{shot['id']:02d}_{shot['name']}.mp4'\n")
        f.write("EOF\n")
        f.write("ffmpeg -y -f concat -safe 0 -i clips_list.txt -c copy final/episode.mp4\n")

    try:
        os.chmod(ffmpeg_script, 0o755)
    except Exception:
        pass

    return episode_folder


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Zupi Producer: generates episode folders with snapshot + Veo prompts."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    create = sub.add_parser("create", help="Create an episode from a template")
    create.add_argument(
        "--template",
        required=True,
        help="Path to template YAML (e.g., templates/adventure_light.yaml)",
    )
    create.add_argument("--out", default=os.path.join(ROOT, "output"), help="Output folder")
    create.add_argument("--title", default=None, help="Override episode title")

    args = parser.parse_args()

    if args.cmd == "create":
        template_path = args.template
        if not os.path.isabs(template_path):
            template_path = os.path.join(ROOT, template_path)

        out_dir = args.out
        if not os.path.isabs(out_dir):
            out_dir = os.path.join(ROOT, out_dir)

        ensure_dir(out_dir)
        folder = generate_episode(template_path, out_dir, args.title)
        print(f"✅ Episode generated at: {folder}")
        print("Next steps:")
        print("- Use ./snapshots_prompts/*.txt to generate keyframes (images).")
        print("- Use ./animation_prompts/*.txt to animate on Veo 3.")
        print("- Put exported clips in ./clips and run ./join_clips.sh (optional).")


if __name__ == "__main__":
    main()
