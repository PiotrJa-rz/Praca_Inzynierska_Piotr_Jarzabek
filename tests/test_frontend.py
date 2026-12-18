from pathlib import Path
import unittest


FRONTEND_HTML = (
    Path(__file__).resolve().parents[1] / "frontend" / "index.html"
)


class FrontendLayoutTests(unittest.TestCase):
    def setUp(self):
        self.html = FRONTEND_HTML.read_text(encoding="utf-8")

    def test_exposes_query_and_fullscreen_map_views(self):
        self.assertIn('id="viewTabs"', self.html)
        self.assertIn('data-view="query"', self.html)
        self.assertIn('data-view="map"', self.html)
        self.assertIn('id="queryView"', self.html)
        self.assertIn('id="mapView"', self.html)

    def test_fullscreen_map_has_chat_widget_and_map(self):
        self.assertIn('id="mapQueryForm"', self.html)
        self.assertIn('id="mapQueryInput"', self.html)
        self.assertIn('id="fullMap"', self.html)
        self.assertNotIn('class="map-sidebar"', self.html)

    def test_chat_widget_is_a_launcher_in_the_bottom_right_corner(self):
        self.assertRegex(
            self.html,
            r"\.chat-widget\s*\{[^}]*position:\s*fixed;[^}]*"
            r"right:\s*24px;[^}]*bottom:\s*24px;",
        )
        self.assertIn('id="mapChatLauncher"', self.html)
        self.assertIn('aria-controls="mapChatPanel"', self.html)
        self.assertIn('aria-expanded="false"', self.html)
        self.assertIn('id="mapChatPanel"', self.html)
        self.assertIn('id="mapChatClose"', self.html)
        self.assertIn('id="mapChatUnread"', self.html)

    def test_chat_widget_has_assistant_affordances(self):
        self.assertIn('class="chat-suggestions"', self.html)
        self.assertIn("data-suggestion=", self.html)
        self.assertIn("typing-indicator", self.html)
        self.assertIn("function setChatOpen(open)", self.html)
        self.assertIn("event.key === 'Escape'", self.html)
        self.assertIn("chat-time", self.html)

    def test_chat_can_start_a_new_conversation(self):
        self.assertIn('id="mapChatReset"', self.html)
        self.assertIn('aria-label="Nowa rozmowa"', self.html)
        self.assertIn(".chat-explanation", self.html)
        self.assertIn(".chat-code", self.html)

    def test_page_uses_modern_typography(self):
        self.assertIn("fonts.googleapis.com", self.html)
        self.assertIn("Inter", self.html)

    def test_map_view_has_chat_history_and_composer(self):
        self.assertIn('id="mapChatMessages"', self.html)
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn('<textarea id="mapQueryInput"', self.html)
        self.assertIn('id="mapChatSendBtn"', self.html)

    def test_map_view_formats_search_outcomes_as_assistant_messages(self):
        self.assertIn("appendMapChatMessage", self.html)
        self.assertIn("Udało się znaleźć", self.html)
        self.assertIn("Niestety, nie znaleziono żadnych obiektów", self.html)
        self.assertIn("Nie udało się połączyć z backendem", self.html)

    def test_map_chat_loading_does_not_update_query_view_status(self):
        self.assertIn("function setLoading(isLoading, fromMap = false)", self.html)
        self.assertIn("setLoading(true, fromMap)", self.html)
        self.assertIn("if (!fromMap) statusEl.textContent", self.html)

    def test_both_searches_share_map_fitting_behavior(self):
        self.assertIn("async function runQuery", self.html)
        self.assertIn("map.fitBounds", self.html)
        self.assertIn("invalidateSize()", self.html)

    def test_frontend_contains_road_line_rendering(self):
        self.assertIn("wktLineStringToLatLngs", self.html)
        self.assertIn("wktMultiLineStringToLatLngs", self.html)
        self.assertIn("L.polyline", self.html)
        self.assertIn("Droga bez nazwy", self.html)

    def test_map_view_hides_brand_but_keeps_view_tabs(self):
        self.assertIn(".map-mode .brand", self.html)
        self.assertIn(
            "document.body.classList.toggle('map-mode', showMap)",
            self.html,
        )


if __name__ == "__main__":
    unittest.main()
