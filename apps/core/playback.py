from typing import Any


def resolve_playback_source(record: Any, blossom_probe_success: bool) -> dict[str, Any]:
    """
    Resolve Plyr.js playback source cascading from Blossom BUD-01 to external embed.
    Conforms to OMNI-CREATOR-SPEC-V1 §6.2 (Test Vector 2).

    Supports both dictionary records (matching OMNI-CREATOR-SPEC-V1 §6.2 test vector)
    and VideoEntry model instances.
    """
    # 1. Dictionary record input (§6.2 Test Vector 2)
    if isinstance(record, dict):
        mirrors = record.get("mirrors") or {}
        if blossom_probe_success and "blossom_mirror" in mirrors:
            return {
                "type": mirrors["blossom_mirror"].get("mime_type", "video/mp4"),
                "src": mirrors["blossom_mirror"]["url"],
                "provider": "html5",
                "badge": "⚡ Sovereign Blossom Mirror",
            }
        external_embeds = record.get("external_embeds") or {}
        for prov in ("odysee", "youtube", "rumble", "peertube"):
            if prov in external_embeds:
                src_url = (
                    external_embeds[prov].get("embed_url")
                    or external_embeds[prov].get("url", "")
                )
                return {
                    "type": "embed",
                    "src": src_url,
                    "provider": prov,
                }
        if external_embeds:
            first_prov = next(iter(external_embeds.keys()))
            src_url = (
                external_embeds[first_prov].get("embed_url")
                or external_embeds[first_prov].get("url", "")
            )
            return {
                "type": "embed",
                "src": src_url,
                "provider": first_prov,
            }
        return {"type": "none", "src": "", "provider": "none"}

    # 2. VideoEntry model instance
    blossom_url = getattr(record, "blossom_url", None)
    if blossom_probe_success and blossom_url:
        return {
            "type": "video/mp4",
            "src": blossom_url,
            "provider": "html5",
            "badge": "⚡ Sovereign Blossom Mirror",
        }

    provider = getattr(record, "external_provider", "none") or "none"
    embed_url = getattr(record, "external_embed_url", None) or getattr(record, "external_url", "")
    return {
        "type": "embed" if provider != "none" else "none",
        "src": embed_url,
        "provider": provider,
    }
