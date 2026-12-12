import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from PySide6.QtCore import Qt,QPoint,QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from app import Corner


class InteractionTest(unittest.TestCase):
    def test_closing_host_while_editing_hides_pet_and_dismisses_dialog(self):
        app = QApplication.instance() or QApplication([])
        for host in ('Codex', 'Antigravity'):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as folder:
                prefs = QSettings(str(Path(folder)/'prefs.ini'), QSettings.Format.IniFormat)
                with patch('app.QSettings', return_value=prefs):
                    pet = Corner(host)
                pet.follow.stop()
                pet.last_host = (7, 1000, 800, 1000, 800)
                panel = pet.editing = Mock()
                pet.show()
                with patch('app.host_visible', side_effect=[True, False]), \
                     patch('app.QApplication.activeModalWidget') as modal, patch('app.position') as move:
                    pet.track()
                    self.assertTrue(pet.isVisible())
                    modal.return_value.reject.assert_not_called()
                    pet.track()
                    self.assertFalse(pet.isVisible())
                    self.assertIsNone(pet.last_host)
                    modal.return_value.reject.assert_called_once()
                    panel.reject.assert_called_once()
                    move.assert_not_called()
                pet.close()

    def test_click_through_drag_and_mute(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            prefs=QSettings(str(Path(folder)/"prefs.ini"),QSettings.Format.IniFormat)
            with patch('app.QSettings',return_value=prefs):
                pet=Corner("Codex")
            pet.follow.stop()
            pet.last_host=(1,1200,900,1000,800)
            with patch.object(pet,'refresh'),patch.object(pet,'play_voice') as voice,patch('app.travel',return_value=(700,500)),patch('app.position'):
                click=lambda point:QTest.mouseClick(pet,Qt.MouseButton.LeftButton,pos=point)
                click(QPoint(200,190))
                self.assertTrue(pet.expanded)
                self.assertEqual(pet.page,-1)
                self.assertCountEqual(pet.order,range(len(pet.lines)))
                for i,index in enumerate(pet.order):
                    line=pet.lines[index]
                    click(QPoint(100,55))
                    self.assertEqual(pet.page,i)
                    voice.assert_called_with(line['wav'],pet.volume)
                click(QPoint(100,55))
                self.assertFalse(pet.expanded)
                calls=voice.call_count
                QTest.mousePress(pet,Qt.MouseButton.LeftButton,pos=QPoint(200,190))
                QTest.mouseMove(pet,QPoint(155,158))
                QTest.mouseRelease(pet,Qt.MouseButton.LeftButton,pos=QPoint(155,158))
                self.assertFalse(pet.expanded)
                self.assertEqual(voice.call_count,calls)
                self.assertLess(prefs.value('x',1.,type=float),1.)
                channel=Mock()
                pet.voice=channel
                pet.sound.click()
                channel.stop.assert_called_once()
                self.assertTrue(prefs.value('mute',False,type=bool))
            pet.close()
    def test_settings_report_then_done_preserves_visible_card(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QContextMenuEvent
        from PySide6.QtWidgets import QPushButton
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            prefs=QSettings(str(Path(folder)/"prefs.ini"),QSettings.Format.IniFormat)
            with patch("app.QSettings",return_value=prefs):
                pet=Corner("Codex")
            pet.follow.stop()
            pet.last_host=(7,1000,800,1000,800)
            pet.show()
            def choose(label):
                def click():
                    panel=app.activeModalWidget()
                    button=next(b for b in panel.findChildren(QPushButton) if b.text()==label)
                    QTest.mouseClick(button,Qt.MouseButton.LeftButton)
                QTimer.singleShot(0,click)
                pet.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse,QPoint(),QPoint(50,50)))
            with patch("app.position"),patch("app.host_scale",return_value=1),patch("app.return_to_host"),patch.object(pet,"refresh") as fetch:
                choose("报账")
                self.assertTrue(pet.expanded)
                self.assertIsNotNone(pet.card)
                fetch.assert_called_once()
                size=pet.size()
                choose("完成")
                self.assertTrue(pet.expanded)
                self.assertEqual(pet.size(),size)
                self.assertEqual(pet.last_host[0],7)
                self.assertTrue(pet.collapse.isActive())
                target=pet.last_host
                with patch("app.QSystemTrayIcon.isSystemTrayAvailable",return_value=True), \
                     patch("app.foreground",return_value=target) as foreground, \
                     patch.object(pet,"poll_activity"):
                    choose("隐藏挂件")
                    self.assertFalse(pet.isVisible())
                    self.assertFalse(pet.expanded)
                    pet.track()
                    foreground.assert_not_called()
                    pet.restore_menu.actions()[0].trigger()
                    pet.track()
                    self.assertTrue(pet.isVisible())
                    self.assertEqual(pet.last_host,target)
            pet.close()
