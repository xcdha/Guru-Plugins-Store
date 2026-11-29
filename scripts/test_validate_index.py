import json
import os
import unittest

import validate_index

_SCHEMA_PATH = os.path.join(validate_index.ROOT, "schema", "index.schema.json")

try:
    import jsonschema

    _HAS_JSONSCHEMA = True
except ImportError:
    _HAS_JSONSCHEMA = False


def _load_schema():
    with open(_SCHEMA_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _make_plugin(pid, author=None, **extra):
    if author is None:
        author = pid.split(".", 1)[0] if "." in pid else pid
    plugin = {
        "id": pid,
        "name": "test",
        "description": "test",
        "author": author,
        "repository": "https://github.com/test/test",
    }
    plugin.update(extra)
    return plugin


def _make_index(pid, author=None, **extra):
    return {"schema_version": 1, "plugins": [_make_plugin(pid, author, **extra)]}


class PluginIdentityTest(unittest.TestCase):
    def test_ascii_identity_and_asset_name_remain_unchanged(self):
        plugin_id = "author-name.sample-plugin"
        self.assertTrue(validate_index.valid_plugin_identity(plugin_id, "author-name"))
        self.assertEqual(
            "author-name.sample-plugin_1.2.3.zip",
            validate_index.asset_name(plugin_id, "1.2.3"),
        )
        self.assertEqual(
            "1.2.3",
            validate_index.asset_version(plugin_id, "author-name.sample-plugin_1.2.3.zip"),
        )

    def test_chinese_identity_and_publisher_share_the_same_namespace(self):
        plugin_id = "中文.示例插件"
        publisher = "中文"
        self.assertTrue(validate_index.valid_plugin_identity(plugin_id, publisher))
        asset = "cn-5d53b86adde587401f28cc5c58687d8d5f5a7a03d9835f49333dff9f3eadebc9_1.2.3.zip"
        self.assertEqual(asset, validate_index.asset_name(plugin_id, "1.2.3"))
        self.assertEqual("1.2.3", validate_index.asset_version(plugin_id, asset))

    def test_mismatched_publisher_and_unsupported_id_characters_are_rejected(self):
        self.assertFalse(
            validate_index.valid_plugin_identity("中文.示例插件", "作者")
        )
        for plugin_id in ("中文.坏_名", "中文.Upper", "中文.名." + "长" * 33):
            self.assertIsNone(validate_index.PLUGIN_ID.fullmatch(plugin_id), plugin_id)
        for publisher in ("中文.", "Upper", "中文_作者"):
            self.assertIsNone(validate_index.PUBLISHER.fullmatch(publisher), publisher)


class ReleaseAssetStemTest(unittest.TestCase):
    def test_ascii_id_uses_raw_id_as_stem(self):
        self.assertEqual("jieapi.desktop-pet", validate_index.release_asset_stem("jieapi.desktop-pet"))

    def test_chinese_id_uses_cn_hash_stem(self):
        self.assertEqual(
            "cn-5d53b86adde587401f28cc5c58687d8d5f5a7a03d9835f49333dff9f3eadebc9",
            validate_index.release_asset_stem("中文.示例插件"),
        )

    def test_distinct_chinese_ids_produce_distinct_stems(self):
        s1 = validate_index.release_asset_stem("中文.示例插件")
        s2 = validate_index.release_asset_stem("中文.另一个插件")
        self.assertNotEqual(s1, s2)


class FindAssetTest(unittest.TestCase):
    """find_asset 锁定/无锁匹配，含排除其他 ID 与旧 ASCII 兼容。"""

    @staticmethod
    def _asset(name, download_url="https://example.com/" + "x" * 40):
        return {"name": name, "size": 1024, "browser_download_url": download_url}

    @staticmethod
    def _release(assets, draft=False, tag="v1.0.0"):
        return {"draft": draft, "tag_name": tag, "assets": assets}

    def test_locked_version_matches_exact_asset_name(self):
        pid = "author.sample"
        releases = [self._release([self._asset("author.sample_1.0.0.zip")])]
        plugin = _make_plugin(pid, version="1.0.0")
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertIsNotNone(asset)
        self.assertEqual("1.0.0", version)

    def test_locked_version_excludes_other_plugin_assets(self):
        pid = "author.sample"
        releases = [
            self._release([
                self._asset("author.other_1.0.0.zip"),
                self._asset("author.sample_1.0.0.zip"),
            ])
        ]
        plugin = _make_plugin(pid, version="1.0.0")
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertIsNotNone(asset)
        self.assertEqual("author.sample_1.0.0.zip", asset["name"])
        self.assertEqual("1.0.0", version)

    def test_locked_version_returns_none_when_not_found(self):
        pid = "author.sample"
        releases = [self._release([self._asset("author.other_1.0.0.zip")])]
        plugin = _make_plugin(pid, version="1.0.0")
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertIsNone(asset)
        self.assertIsNone(version)

    def test_unlocked_picks_highest_semver(self):
        pid = "author.sample"
        releases = [
            self._release([
                self._asset("author.sample_1.0.0.zip"),
                self._asset("author.sample_2.0.0.zip"),
                self._asset("author.sample_1.5.0.zip"),
            ])
        ]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertEqual("2.0.0", version)
        self.assertEqual("author.sample_2.0.0.zip", asset["name"])

    def test_unlocked_excludes_other_plugin_assets(self):
        pid = "author.sample"
        releases = [
            self._release([
                self._asset("author.other_9.9.9.zip"),
                self._asset("author.sample_1.0.0.zip"),
            ])
        ]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertEqual("1.0.0", version)

    def test_unlocked_excludes_draft_releases(self):
        pid = "author.sample"
        releases = [
            self._release([self._asset("author.sample_2.0.0.zip")], draft=True),
            self._release([self._asset("author.sample_1.0.0.zip")], draft=False),
        ]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertEqual("1.0.0", version)

    def test_unlocked_returns_none_when_no_matching_asset(self):
        pid = "author.sample"
        releases = [self._release([self._asset("author.other_1.0.0.zip")])]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertIsNone(asset)

    def test_chinese_locked_version_matches_cn_hash_asset(self):
        pid = "中文.示例插件"
        asset_name = validate_index.asset_name(pid, "1.0.0")
        releases = [self._release([self._asset(asset_name)])]
        plugin = _make_plugin(pid, version="1.0.0")
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertIsNotNone(asset)
        self.assertEqual("1.0.0", version)

    def test_chinese_unlocked_matches_cn_hash_assets_only(self):
        pid = "中文.示例插件"
        other_pid = "中文.另一个插件"
        releases = [
            self._release([
                self._asset(validate_index.asset_name(other_pid, "9.9.9")),
                self._asset(validate_index.asset_name(pid, "1.0.0")),
                self._asset(validate_index.asset_name(pid, "2.0.0")),
            ])
        ]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertEqual("2.0.0", version)

    def test_ascii_compat_old_style_asset_still_matched(self):
        """旧宿主发布的不含版本号的资产前缀仍可被无锁模式匹配。"""
        pid = "author.sample"
        releases = [self._release([self._asset("author.sample_1.2.3.zip")])]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertEqual("1.2.3", version)

    def test_unlocked_skips_v_prefixed_versions(self):
        pid = "author.sample"
        releases = [self._release([self._asset("author.sample_v1.0.0.zip")])]
        plugin = _make_plugin(pid)
        asset, version = validate_index.find_asset(releases, plugin)
        self.assertIsNone(asset)


@unittest.skipUnless(_HAS_JSONSCHEMA, "jsonschema not available")
class SchemaBoundaryTest(unittest.TestCase):
    """JSON Schema 边界测试：字符范围、长度、尾随换行。"""

    @classmethod
    def setUpClass(cls):
        cls.schema = _load_schema()
        cls.validator = jsonschema.Draft202012Validator(cls.schema)

    def _check_id(self, pid, author=None):
        index = _make_index(pid, author)
        errs = list(self.validator.iter_errors(index))
        return [e for e in errs if "id" in str(e.absolute_path) or "author" in str(e.absolute_path)]

    def test_valid_ascii_id_passes(self):
        self.assertEqual([], self._check_id("author-name.sample-plugin"))

    def test_valid_chinese_id_passes(self):
        self.assertEqual([], self._check_id("中文.示例插件", "中文"))

    def test_valid_mixed_segment_passes(self):
        self.assertEqual([], self._check_id("jieapi.插件名", "jieapi"))

    def test_uppercase_rejected(self):
        self.assertTrue(self._check_id("Author.sample"))
        self.assertTrue(self._check_id("author.Sample"))

    def test_underscore_rejected(self):
        self.assertTrue(self._check_id("author_name.sample"))
        self.assertTrue(self._check_id("author.sample_name", "author"))

    def test_segment_too_long_rejected(self):
        long_seg = "a" * 33
        self.assertTrue(self._check_id(f"author.{long_seg}"))
        self.assertTrue(self._check_id(f"author.sample", long_seg))

    def test_segment_max_32_accepted(self):
        seg = "a" * 32
        self.assertEqual([], self._check_id(f"{seg}.sample", seg))

    def test_trailing_newline_rejected(self):
        self.assertTrue(self._check_id("author.sample\n"))
        self.assertTrue(self._check_id("author.sample", "author\n"))

    def test_leading_newline_rejected(self):
        self.assertTrue(self._check_id("\nauthor.sample"))

    def test_cjk_extension_b_rejected(self):
        """U+20000 (CJK Ext B) 不在允许范围内。"""
        ext_b = "\U00020000"
        self.assertTrue(self._check_id(f"author.{ext_b}test"))

    def test_cjk_extension_a_accepted(self):
        """U+3400 (CJK Ext A) 在允许范围内。"""
        ext_a = "\u3400"
        self.assertEqual([], self._check_id(f"author.{ext_a}test", "author"))

    def test_digit_only_segment_rejected(self):
        self.assertTrue(self._check_id("123.sample"))
        self.assertTrue(self._check_id("author.123", "author"))

    def test_hyphen_only_segment_rejected(self):
        self.assertTrue(self._check_id("-author.sample"))

    def test_empty_segments_rejected(self):
        self.assertTrue(self._check_id(".sample"))
        self.assertTrue(self._check_id("author."))

    def test_three_segments_rejected(self):
        self.assertTrue(self._check_id("author.name.extra"))

    def test_no_dot_rejected(self):
        self.assertTrue(self._check_id("authorname"))

    def test_existing_index_passes_schema(self):
        index_path = os.path.join(validate_index.ROOT, "index.json")
        with open(index_path, encoding="utf-8") as fh:
            index = json.load(fh)
        errs = list(self.validator.iter_errors(index))
        self.assertEqual([], errs, f"Existing index has schema errors: {errs[:3]}")


if __name__ == "__main__":
    unittest.main()
