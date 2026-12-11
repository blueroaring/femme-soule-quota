import os
import unittest
from unittest.mock import Mock, patch

import host_window


@unittest.skipUnless(os.name == 'nt', 'Windows window selection')
class WindowsWindowTest(unittest.TestCase):
    def test_foreground_rejects_menu_popups_and_invisible_windows(self):
        for host, executable in [('Codex', 'Codex.exe'), ('Antigravity', 'Antigravity IDE.exe')]:
            with self.subTest(host=host), patch.object(host_window, 'user') as user, \
                 patch.object(host_window, 'host_visible', return_value=True) as visible, \
                 patch.object(host_window.psutil, 'Process', return_value=Mock(exe=Mock(return_value=executable))):
                hwnd = 123
                user.GetForegroundWindow.return_value = hwnd
                user.GetAncestor.return_value = hwnd
                user.GetWindow.return_value = None
                user.GetWindowLongPtrW.return_value = 0

                name = 'Chrome_WidgetWin_1'

                def window_class(_hwnd, buffer, _size):
                    buffer.value = name
                    return len(buffer.value)

                def rect(_hwnd, result):
                    result._obj.right = 1000
                    result._obj.bottom = 800
                    return True

                user.GetClassNameW.side_effect = window_class
                user.GetClientRect.side_effect = rect
                self.assertEqual(host_window.foreground(host), (hwnd, 1000, 800, 1000, 800))
                user.GetAncestor.assert_called_with(hwnd, 2)
                for owner, style, is_visible, name in [
                    (1, 0, True, 'Chrome_WidgetWin_1'),
                    (None, 0x80, True, 'Chrome_WidgetWin_1'),
                    (None, 0, False, 'Chrome_WidgetWin_1'),
                    (None, 0, True, '#32768'),
                ]:
                    user.GetWindow.return_value = owner
                    user.GetWindowLongPtrW.return_value = style
                    visible.return_value = is_visible
                    self.assertIsNone(host_window.foreground(host))
