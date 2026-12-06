"""Vector SVG icon generator for crisp, DPI-independent UI icons."""

from PySide6.QtCore import Qt, QByteArray, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer


_SVG_PATHS = {
    "logo": """
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.8" stroke-dasharray="3 2" fill="none"/>
        <circle cx="12" cy="12" r="5" stroke="{color}" stroke-width="1.8" fill="none"/>
        <circle cx="12" cy="12" r="2" fill="{color}"/>
    """,
    "dashboard": """
        <rect x="3" y="3" width="8" height="8" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <rect x="13" y="3" width="8" height="5" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <rect x="13" y="10" width="8" height="11" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <rect x="3" y="13" width="8" height="8" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
    """,
    "network": """
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M3.6 9h16.8M3.6 15h16.8" stroke="{color}" stroke-width="1.6" fill="none"/>
        <ellipse cx="12" cy="12" rx="4" ry="9" stroke="{color}" stroke-width="1.6" fill="none"/>
    """,
    "android": """
        <rect x="5" y="9" width="14" height="10" rx="2.5" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M7.5 9a4.5 4.5 0 0 1 9 0" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M8.5 5.2L7 3M15.5 5.2L17 3" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
        <circle cx="9.8" cy="7.2" r="0.8" fill="{color}"/>
        <circle cx="14.2" cy="7.2" r="0.8" fill="{color}"/>
    """,
    "mirror": """
        <rect x="7" y="2.5" width="10" height="19" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <line x1="10.5" y1="18.5" x2="13.5" y2="18.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
        <path d="M10 9l4 2.5-4 2.5V9z" fill="{color}"/>
    """,
    "settings": """
        <circle cx="12" cy="12" r="3" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M12 2.5v2.2M12 19.3v2.2M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
    """,
    "about": """
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.8" fill="none"/>
        <line x1="12" y1="11" x2="12" y2="16.5" stroke="{color}" stroke-width="1.9" stroke-linecap="round"/>
        <circle cx="12" cy="7.8" r="1" fill="{color}"/>
    """,
    "mobile": """
        <rect x="6.5" y="2.5" width="11" height="19" rx="2.2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <line x1="10.5" y1="18.5" x2="13.5" y2="18.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
    """,
    "computer": """
        <rect x="3" y="4" width="18" height="12" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M8 20h8M12 16v4" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
    """,
    "tv": """
        <rect x="2.5" y="5" width="19" height="12.5" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M8.5 20.5h7M12 17.5v3" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
    """,
    "printer": """
        <path d="M7 8V4h10v4" stroke="{color}" stroke-width="1.8" fill="none"/>
        <rect x="4" y="8" width="16" height="8" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <rect x="7" y="13" width="10" height="7" rx="1" stroke="{color}" stroke-width="1.8" fill="#0d1321"/>
    """,
    "iot": """
        <path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.8c.7.6 1 1.3 1 2.2h5c0-.9.3-1.6 1-2.2A6 6 0 0 0 12 3z" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    """,
    "router": """
        <rect x="3" y="13" width="18" height="6.5" rx="2" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M7 13V8M17 13V8M12 13V6" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
        <circle cx="7" cy="16.2" r="0.9" fill="{color}"/>
        <circle cx="11" cy="16.2" r="0.9" fill="{color}"/>
        <path d="M8.5 4.5a5 5 0 0 1 7 0" stroke="{color}" stroke-width="1.6" stroke-linecap="round" fill="none"/>
    """,
    "unknown": """
        <path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" fill="none"/>
        <path d="M12 12l8-4.5M12 12v9M12 12L4 7.5" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" fill="none"/>
    """,
    "wifi": """
        <path d="M2.5 8.5a14 14 0 0 1 19 0M5.8 12a9.5 9.5 0 0 1 12.4 0M9.2 15.5a4.8 4.8 0 0 1 5.6 0" stroke="{color}" stroke-width="1.9" stroke-linecap="round" fill="none"/>
        <circle cx="12" cy="19" r="1.3" fill="{color}"/>
    """,
    "scan": """
        <path d="M13 2L4.5 13.5H11l-1 8.5 8.5-11.5H12l1-8.5z" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" fill="none"/>
    """,
    "online": """
        <circle cx="12" cy="12" r="5" fill="{color}"/>
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.6" stroke-opacity="0.35" fill="none"/>
    """,
}


def render_svg_pixmap(name: str, color: str = "#38bdf8", size: int = 20) -> QPixmap:
    """Render an inline SVG icon at exact pixel size with crisp antialiasing."""
    body = _SVG_PATHS.get(name, _SVG_PATHS["unknown"]).format(color=color)
    svg_xml = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
    renderer = QSvgRenderer(QByteArray(svg_xml.encode("utf-8")))
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter)
    painter.end()
    return pixmap


def get_svg_icon(name: str, color: str = "#94a3b8", size: int = 18) -> QIcon:
    """Return a QIcon backed by crisp rendered SVG."""
    return QIcon(render_svg_pixmap(name, color=color, size=size))
