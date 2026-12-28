"""Browser Play has free C64 ROMs only; the owner's own files are used when they are there."""

from test_api import _scan


def test_disks_need_the_owners_drive_rom(app_client, tmp_path):
    lib = tmp_path / "C64"
    lib.mkdir()
    (lib / "Elite (1985)(Firebird).d64").write_bytes(bytes(174848))
    (lib / "Pitstop (1983)(Epyx).prg").write_bytes(b"\x01\x08" + b"\xea" * 40)
    with app_client() as c:
        _scan(c, lib)
        ids = {g["title"]: g["id"] for g in c.get("/api/library").json()["items"]}

        def info(title):
            return c.get(f"/api/games/{ids[title]}/emulator").json()

        assert info("Elite")["files"][0]["needsRom"] == "dos1541.bin" and info("Elite")["roms"] == {}
        assert info("Pitstop")["files"][0]["needsRom"] is None
        assert c.get("/api/emulator/roms/dos1541.bin").status_code == 404

        own = c.app.state.container.settings.data_path / "c64-roms"
        own.mkdir()
        (own / "dos1541.bin").write_bytes(b"\x01" * 16384)
        (own / "kernal.bin").write_bytes(b"too short")             # not a ROM: ignored
        (own / "secret.bin").write_bytes(b"\x01" * 8192)
        assert info("Elite")["files"][0]["needsRom"] is None
        assert info("Elite")["roms"] == {"dos1541": "/api/emulator/roms/dos1541.bin"}
        assert c.get("/api/emulator/roms/dos1541.bin").content == b"\x01" * 16384
        for name in ("kernal", "secret", "..%2F..%2Fconsole"):
            assert c.get(f"/api/emulator/roms/{name}.bin").status_code == 404
