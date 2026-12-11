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
