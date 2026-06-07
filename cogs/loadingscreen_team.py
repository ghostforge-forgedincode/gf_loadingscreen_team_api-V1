# ============================================================
# GhostForge | Loadingscreen Team API
# Created by B2D2 | GhostForge
# License: GhostForge Free Use License (GF-FUL) v1.0
# ============================================================

# cogs/loadingscreen_team.py

from __future__ import annotations

import os
import json
import re
from pathlib import Path
from datetime import datetime, timezone

from aiohttp import web

import discord
from discord.ext import commands


# ============================================================
# API CONFIG
# ============================================================

LOADSCREEN_API_HOST = os.getenv("LOADSCREEN_API_HOST", "127.0.0.1")
LOADSCREEN_API_PORT = int(os.getenv("LOADSCREEN_API_PORT", "8081"))

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

TEAMLIST_CONFIG_FILE = DATA_DIR / "teamlist_config.json"
ZUSATZROLLEN_CONFIG_FILE = DATA_DIR / "zusatzrollen_config.json"


# ============================================================
# FESTE TEAMRÄNGE
# Diese Rollen werden IMMER vor Zusatzrollen geprüft.
# Wenn deine teamlist_config.json veraltet ist, retten diese Rollen
# trotzdem die korrekte Einordnung.
# ============================================================

FORCED_TEAM_RANKS = [
    {"name": "Projektinhaber", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Projektleitung", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Stv. Projektleitung", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Super Administration", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Administration", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Head-Moderation", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Moderation", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Test-Moderation", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Sr. Support", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Support", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Test-Support", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
]


DEFAULT_ZUSATZROLLEN = [
    {"name": "Fraktionsverwaltung", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Entbannungs Management", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Rückerstattungs Management", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Entwickler", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Fahrzeugentwicklung", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Modellierung", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Community Management", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Guide", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Social Media Management", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
    {"name": "Analyst", "role_id": DURCH_ECHTE_IDS_ERSETZEN},
]


class LoadingscreenTeamCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

        self.web_app: web.Application | None = None
        self.web_runner: web.AppRunner | None = None
        self.web_site: web.TCPSite | None = None

        self.bot.loop.create_task(self.start_api())

    async def cog_unload(self):
        await self.stop_api()

    # ============================================================
    # API START / STOP
    # ============================================================

    async def start_api(self):
        await self.bot.wait_until_ready()

        self.web_app = web.Application()

        self.web_app.router.add_get("/loadingscreen/team", self.handle_team)
        self.web_app.router.add_get("/loadingscreen/health", self.handle_health)
        self.web_app.router.add_get("/loadingscreen/debug", self.handle_debug)

        self.web_app.router.add_options("/loadingscreen/team", self.handle_options)
        self.web_app.router.add_options("/loadingscreen/debug", self.handle_options)

        self.web_runner = web.AppRunner(self.web_app)
        await self.web_runner.setup()

        self.web_site = web.TCPSite(
            self.web_runner,
            LOADSCREEN_API_HOST,
            LOADSCREEN_API_PORT
        )

        await self.web_site.start()

        print(
            f"[LoadingscreenTeam] API läuft auf "
            f"http://{LOADSCREEN_API_HOST}:{LOADSCREEN_API_PORT}"
        )

    async def stop_api(self):
        try:
            if self.web_runner:
                await self.web_runner.cleanup()
        except Exception:
            pass

    # ============================================================
    # BASICS
    # ============================================================

    def cors_headers(self) -> dict[str, str]:
        return {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        }

    async def handle_options(self, request: web.Request):
        return web.Response(status=204, headers=self.cors_headers())

    async def handle_health(self, request: web.Request):
        return web.json_response(
            {
                "ok": True,
                "service": "LoadingscreenTeam",
                "time": datetime.now(timezone.utc).isoformat(),
            },
            headers=self.cors_headers()
        )

    async def get_guild(self) -> discord.Guild | None:
        if not self.bot.guilds:
            return None

        guild = self.bot.guilds[0]

        if not guild.chunked:
            try:
                await guild.chunk(cache=True)
            except Exception as error:
                print(f"[LoadingscreenTeam] Mitglieder konnten nicht vollständig geladen werden: {error}")

        return guild

    # ============================================================
    # CONFIG LOADING
    # ============================================================

    def load_json_file(self, path: Path) -> dict:
        try:
            if not path.exists():
                return {}

            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)

            return data if isinstance(data, dict) else {}

        except Exception as error:
            print(f"[LoadingscreenTeam] JSON konnte nicht geladen werden: {path} | {error}")
            return {}

    def normalize_entries(self, entries: list[dict]) -> list[dict]:
        output: list[dict] = []

        if not isinstance(entries, list):
            return output

        for entry in entries:
            if not isinstance(entry, dict):
                continue

            try:
                role_id = int(entry.get("role_id", 0) or 0)
            except Exception:
                role_id = 0

            name = str(entry.get("name", "")).strip()

            if role_id <= 0 or not name:
                continue

            output.append({
                "name": name,
                "role_id": role_id,
            })

        return output

    def unique_by_role_id(self, entries: list[dict]) -> list[dict]:
        seen: set[int] = set()
        output: list[dict] = []

        for entry in entries:
            role_id = int(entry["role_id"])

            if role_id in seen:
                continue

            seen.add(role_id)
            output.append(entry)

        return output

    def get_team_ranks(self) -> list[dict]:
        config = self.load_json_file(TEAMLIST_CONFIG_FILE)
        config_ranks = self.normalize_entries(config.get("ranks", []))

        return self.unique_by_role_id(FORCED_TEAM_RANKS + config_ranks)

    def get_extra_roles(self) -> list[dict]:
        config = self.load_json_file(ZUSATZROLLEN_CONFIG_FILE)
        config_roles = self.normalize_entries(config.get("roles", []))

        return self.unique_by_role_id(config_roles + DEFAULT_ZUSATZROLLEN)

    # ============================================================
    # DISPLAY HELPER
    # ============================================================

    def clean_display_name(self, value: str) -> str:
        name = str(value or "Unbekannt").strip()

        name = re.sub(r"^\[[^\]]+\]\s*(\||-|»|:)?\s*", "", name).strip()

        name = re.sub(r"\s+", " ", name).strip()

        return name or "Unbekannt"

    def get_role_badge(self, role_name: str, role_key: str) -> str:
        normalized = str(role_name or "").lower().replace("➜", "").strip()

        badge_map = {
            "projektinhaber": "PI",
            "projektleitung": "PL",
            "stv. projektleitung": "SPL",
            "super administration": "SA",
            "administration": "A",
            "head-moderation": "HM",
            "moderation": "M",
            "test-moderation": "TM",
            "sr. support": "SS",
            "support": "S",
            "test-support": "TS",

            "fraktionsverwaltung": "FV",
            "entbannungs management": "EM",
            "rückerstattungs management": "RM",
            "entwickler": "DEV",
            "fahrzeugentwicklung": "FZ",
            "modellierung": "MOD",
            "community management": "CM",
            "guide": "GD",
            "social media management": "SMM",
            "analyst": "ANA",
        }

        if normalized in badge_map:
            return badge_map[normalized]

        words = [
            word for word in normalized.replace("-", " ").split()
            if word
        ]

        if not words:
            return "TEAM" if role_key == "rank" else "ROLE"

        if len(words) == 1:
            return words[0][:4].upper()

        return "".join(word[0].upper() for word in words)[:4]

    def role_color(self, role: discord.Role | None, fallback: str = "#4d9de0") -> str:
        if role and role.color and role.color.value != 0:
            return str(role.color)

        return fallback

    def member_payload(
        self,
        member: discord.Member,
        role_name: str,
        role_key: str,
        role: discord.Role | None
    ) -> dict:
        clean_name = self.clean_display_name(member.display_name or member.name)
        badge = self.get_role_badge(role_name, role_key)

        return {
            "id": str(member.id),
            "name": member.name,
            "display_name": clean_name,
            "raw_display_name": member.display_name or member.name,
            "initial": badge,
            "badge": badge,
            "role_name": role_name,
            "role_key": role_key,
            "color": self.role_color(role),
            "avatar_url": member.display_avatar.url if member.display_avatar else None,
        }

    # ============================================================
    # BUILD TEAM DATA
    # ============================================================

    def pick_highest_extra_role(
        self,
        member: discord.Member,
        extra_roles: list[dict],
        guild: discord.Guild
    ) -> tuple[dict, discord.Role] | None:
        candidates: list[tuple[int, int, dict, discord.Role]] = []

        member_role_ids = {role.id for role in member.roles}

        for index, extra_data in enumerate(extra_roles):
            role = guild.get_role(extra_data["role_id"])

            if role is None:
                continue

            if role.id not in member_role_ids:
                continue

            candidates.append((role.position, -index, extra_data, role))

        if not candidates:
            return None

        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)

        _, _, extra_data, role = candidates[0]
        return extra_data, role

    def build_sections(self, guild: discord.Guild) -> list[dict]:
        team_ranks = self.get_team_ranks()
        extra_roles = self.get_extra_roles()

        sections: list[dict] = []
        already_listed: set[int] = set()

        for rank_data in team_ranks:
            role = guild.get_role(rank_data["role_id"])

            if role is None:
                continue

            members = [
                member for member in role.members
                if not member.bot and member.id not in already_listed
            ]

            members.sort(key=lambda member: self.clean_display_name(member.display_name).lower())

            if not members:
                continue

            section_members = []

            for member in members:
                already_listed.add(member.id)

                section_members.append(
                    self.member_payload(
                        member=member,
                        role_name=rank_data["name"],
                        role_key="rank",
                        role=role
                    )
                )

            sections.append({
                "type": "rank",
                "name": rank_data["name"],
                "role_id": str(role.id),
                "role_name": role.name,
                "color": self.role_color(role),
                "members": section_members,
            })

        extra_section_map: dict[int, dict] = {}

        for extra_data in extra_roles:
            role = guild.get_role(extra_data["role_id"])

            if role is None:
                continue

            extra_section_map[role.id] = {
                "type": "extra",
                "name": extra_data["name"],
                "role_id": str(role.id),
                "role_name": role.name,
                "color": self.role_color(role, "#f0b429"),
                "members": [],
            }

        for member in guild.members:
            if member.bot:
                continue

            if member.id in already_listed:
                continue

            picked = self.pick_highest_extra_role(member, extra_roles, guild)

            if picked is None:
                continue

            extra_data, role = picked
            section = extra_section_map.get(role.id)

            if section is None:
                continue

            section["members"].append(
                self.member_payload(
                    member=member,
                    role_name=extra_data["name"],
                    role_key="extra",
                    role=role
                )
            )

            already_listed.add(member.id)

        for extra_data in extra_roles:
            role = guild.get_role(extra_data["role_id"])

            if role is None:
                continue

            section = extra_section_map.get(role.id)

            if not section:
                continue

            if not section["members"]:
                continue

            section["members"].sort(
                key=lambda item: str(item.get("display_name", "")).lower()
            )

            sections.append(section)

        return sections

    # ============================================================
    # ROUTES
    # ============================================================

    async def handle_team(self, request: web.Request):
        guild = await self.get_guild()

        if guild is None:
            return web.json_response(
                {
                    "ok": False,
                    "error": "Bot ist auf keinem Server.",
                    "sections": [],
                },
                status=500,
                headers=self.cors_headers()
            )

        try:
            sections = self.build_sections(guild)

            return web.json_response(
                {
                    "ok": True,
                    "guild": guild.name,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "sections": sections,
                },
                headers=self.cors_headers()
            )

        except Exception as error:
            print(f"[LoadingscreenTeam] Fehler beim Erstellen der Teamdaten: {error}")

            return web.json_response(
                {
                    "ok": False,
                    "error": str(error),
                    "sections": [],
                },
                status=500,
                headers=self.cors_headers()
            )

    async def handle_debug(self, request: web.Request):
        guild = await self.get_guild()

        if guild is None:
            return web.json_response(
                {
                    "ok": False,
                    "error": "Bot ist auf keinem Server.",
                },
                status=500,
                headers=self.cors_headers()
            )

        target = str(request.query.get("q", "")).lower().strip()

        members = []

        for member in guild.members:
            if member.bot:
                continue

            if target:
                haystack = f"{member.name} {member.display_name} {member.id}".lower()

                if target not in haystack:
                    continue

            roles = sorted(
                [
                    {
                        "id": str(role.id),
                        "name": role.name,
                        "position": role.position,
                        "color": str(role.color),
                    }
                    for role in member.roles
                    if role.name != "@everyone"
                ],
                key=lambda item: item["position"],
                reverse=True
            )

            members.append({
                "id": str(member.id),
                "name": member.name,
                "display_name": member.display_name,
                "clean_display_name": self.clean_display_name(member.display_name),
                "roles": roles,
            })

        return web.json_response(
            {
                "ok": True,
                "guild": guild.name,
                "count": len(members),
                "members": members[:50],
            },
            headers=self.cors_headers()
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(LoadingscreenTeamCog(bot))