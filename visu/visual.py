#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""open
Created on Wed Jan 30 15:07:27 2019

https://github.com/julienGautier77/visu.git

@author: juliengautier(LOA)
for dark style :
pip install qdarkstyle (https://github.com/ColinDuquesnoy/QDarkStyleSheet.git)
for pyqtgraph
pip install pyqtgraph (https://github.com/pyqtgraph/pyqtgraph.git)
conda install pyopengl 3D plot

modified  : 2026/09/22
"""

import pyqtgraph as pg
# pip install pyqtgraph (https://github.com/pyqtgraph/pyqtgraph.git)

from PyQt6.QtWidgets import QApplication, QVBoxLayout, QHBoxLayout, QPushButton
from PyQt6.QtWidgets import QInputDialog, QSlider, QLabel, QSizePolicy, QMenu, QColorDialog
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QLineEdit, QDialog, QDialogButtonBox
from PyQt6.QtWidgets import QMainWindow, QToolButton, QStatusBar, QFrame, QFormLayout, QWidget
from PyQt6.QtGui import QShortcut, QAction, QActionGroup
from PyQt6 import QtCore, QtGui
from PyQt6.QtCore import pyqtSlot, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtGui import QFont
import sys
import time
import os
import re
import subprocess
import urllib.request

import numpy as np
import qdarkstyle  # pip install qdarkstyle https://github.com/ColinDuquesnoy/QDarkStyleSheet  sur conda
from scipy.interpolate import splrep, sproot
from scipy.ndimage import gaussian_filter, median_filter
from PIL import Image
from visu.winspec import SpeFile
from visu.visualLight import SEELIGHT
from visu.winSuppE import WINENCERCLED
from visu.WinCut import GRAPHCUT
from visu.winMeas import MEAS
from visu.WinOption import OPTION
from visu.WinPreference import PREFERENCES
from visu.winLambda import WINLAMBDA, CalibAxisItem
from visu.andor import SifFile
from visu.winFFT import WINFFT
from visu.winMath import WINMATH
from visu.winPointing import WINPOINTING
from visu.winHist import HISTORY
from visu import aboutWindows
from visu.winZoom import ZOOM
from visu.winCrop import WINCROP
#from visu.winSpectro import WINSPECTRO
from visu.spectrum_analysis.winSpectro import WINSPECTRO
# try :
#     from visu.Win3D import GRAPH3D #conda install pyopengl
# except :
#     print ('')

import pathlib
from visu.settings import confVisuPath
import visu

try:
    from laplace_server.server_lhc import ServerLHC
    from laplace_server.protocol import DEVICE_CAMERA
    from laplace_server.server_controller import ServerController
    IS_LHC = True
    print("Running with Server LHC.")
except Exception:
    IS_LHC = False

__version__ = visu.__version__
__author__ = visu.__author__


__all__ = ['SEE', 'runVisu']


class SEE(QMainWindow):
    '''open and plot file :
        SEE(file='nameFile,path=pathFileName,confpath,confMot,name,aff)
        Make plot profile ands differents measurements(max,min mean...)
        Can open .spe .SPE .sif .TIFF files
        file = name of the file to open
        path=path of the file to open
        confpath=path  and  file name of the ini file if =None ini file will
        be the one in visu folder
        confMot usefull if RSAI motors is read
        name= name of the item  in the ini file could be usfull if there is
        more than two visu widget open in the  same   time
            default is  VISU
        kwds :
            aff = "right" or "left" display button on the  right or on the left
            fft="on" or "off" display 1d and 2D fft
            plot3D
    '''

    signalMeas = QtCore.pyqtSignal(object)
    signalEng = QtCore.pyqtSignal(object)
    signalPointing = QtCore.pyqtSignal(object)
    signalPlot = QtCore.pyqtSignal(object)
    signalCrop = QtCore.pyqtSignal(object)
    signalSpectro = QtCore.pyqtSignal(object)
    signalSpectroList = QtCore.pyqtSignal(object)
    signalDisplayed = QtCore.pyqtSignal(object)  # Emit when display a image

    def __init__(self, file=None, path=None, parent=None, **kwds):

        super().__init__()
        self.version = __version__
        self.parent = parent
        self.setStyleSheet(qdarkstyle.load_stylesheet(qt_api='pyqt6'))
        print("data visualisation version :  ", self.version)
        p = pathlib.Path(__file__)
        self.fullscreen = False
        self.setAcceptDrops(True)
        sepa = os.sep

        self.icon = str(p.parent) + sepa + 'icons' + sepa
        self.colorBar = 'flame'
        self.setWindowIcon(QIcon(self.icon+'LOA.png'))
        self.nomFichier = ''
        self.labelValue = ''
        self.aboutWidget = aboutWindows.ABOUT()
        self.signalTrans = dict()  # dict to emit multivariable
        self.frameNumber = 0

        self.threshold = 0
        self.sigma = 0

        self.numSnapbg = 0
        # kwds definition  :

        # Configuration avec valeurs par défaut
        defaults = {
            'name': 'VISU',
            'color': None,
            'roiCross': False,
            'aff': 'right',
            'fft': True,
            'meas': True,
            'encercled': True,
            'winFilter': True,
            'crossSection': True,
            'spectro': False,
            'plot3d': True,
            'math': True,
        }
        
        # Appliquer les valeurs par défaut 
        for key, default_value in defaults.items():
            setattr(self, key, kwds.get(key, default_value))

        if "confpath" in kwds:   # confpath path.file pour le fichier ini.
            self.confpath = kwds["confpath"]
            if self.confpath is None:
                self.conf = QtCore.QSettings(confVisuPath(), QtCore.QSettings.Format.IniFormat)
            else:
                self.conf = QtCore.QSettings(self.confpath, 
                                             QtCore.QSettings.Format.IniFormat)
            print('configuration path of visu : ', self.confpath)

            # print ('conf path visu',self.confpath,self.conf)
        else:
            self.conf = QtCore.QSettings(confVisuPath(),
                                         QtCore.QSettings.Format.IniFormat)

        if "conf" in kwds:  # conf : le QSetting
            self.conf = kwds["conf"]

        if self.fft:
            self.winFFT = WINFFT(conf=self.conf, name=self.name)
            self.winFFT1D = GRAPHCUT(symbol=False, title='FFT 1D', 
                                     conf=self.conf, name=self.name)
    
        if "motRSAI" in kwds:
            self.motRSAI = kwds["motRSAI"]
            if self.motRSAI: 
                self.winM = MEAS(parent=self, conf=self.conf, name=self.name,motRSAI=self.motRSAI)
            else :
                if self.meas:
                    self.winM = MEAS(parent=self, conf=self.conf, name=self.name)
        
        elif 'motA2V' in kwds :
            self.motA2V = kwds["motA2V"]
            if self.motA2V:
                self.winM = MEAS(parent=self, conf=self.conf, name=self.name,motA2V=self.motA2V)
            else :
                if self.meas:
                    self.winM = MEAS(parent=self, conf=self.conf, name=self.name)
        else:
            if self.meas:
                self.winM = MEAS(parent=self, conf=self.conf, name=self.name)


        self.winOpt = OPTION(conf=self.conf, name=self.name, parent=self)
        self.winPref = PREFERENCES(conf=self.conf, name=self.name)
        # circle on the cross : the roiCross argument wins if given,
        # otherwise the choice saved from the preferences window
        if 'roiCross' in kwds:
            self.winPref.checkBoxRoiCross.blockSignals(True)
            self.winPref.checkBoxRoiCross.setChecked(bool(self.roiCross))
            self.winPref.checkBoxRoiCross.blockSignals(False)
        else:
            self.roiCross = self.winPref.checkBoxRoiCross.isChecked()
        self.winLambda = WINLAMBDA(conf=self.conf, name=self.name)
        self.winHistory = HISTORY(self, conf=self.conf, name=self.name)

        
        if self.spectro:
            self.winSpectro = WINSPECTRO(parent=self,conf=self.conf)
        else:
            self.winSpectro = None

        if self.encercled:
            self.winEncercled = WINENCERCLED(parent=self, conf=self.conf,
                                             name=self.name)

        if self.math:
            self.winMath = WINMATH()

        self.winPointing = WINPOINTING(parent=self)
        self.winCoupe = GRAPHCUT(parent=self, symbol=None, conf=self.conf,
                                 name=self.name)

        self.winCrop = WINCROP(parent=self, conf=self.conf)

        self.winHistogram = WINHISTOGRAM(parent=self)

        self.path = path
        self.setWindowTitle('Visualization'+'       v.' + self.version)
        self.bloqKeyboard = True  # block cross by keyboard
        self.bloqq = 1  # block the cross by click on mouse

        # initialize variable :
        self.snapSaveWarningShowed = False
        self.filter = 'origin'  # filter initial value
        self.ite = None
        self.setWindowIcon(QIcon(self.icon+'LOA.png'))
        self.zo = 1  # zoom initial value
        self.scaleAxis = "off"
        self.plotRectZoomEtat = 'Zoom'
        self.angleImage = 0
        self.xcMouse = 0
        self.ycMouse = 0
        self.setup()

        def twoD_Gaussian(x, y, amplitude, xo, yo, sigma_x, sigma_y, theta,
                          offset):
            xo = float(xo)
            yo = float(yo)
            a = ((np.cos(theta)**2)/(2*sigma_x**2) +
                 (np.sin(theta)**2)/(2*sigma_y**2))
            b = (-(np.sin(2*theta))/(4*sigma_x**2) +
                  (np.sin(2*theta))/(4*sigma_y**2))
            c = ((np.sin(theta)**2)/(2*sigma_x**2) +
                 (np.cos(theta)**2)/(2*sigma_y**2))
            gauss = (offset + amplitude*np.exp(- (a*((x-xo)**2) + 2*b*(x-xo)*(y-yo) + c*((y-yo)**2))))
            return gauss

        if file is None:
            # to have a gaussian picture when we start
            self.dimy = 800
            self.dimx = 800
            # Create x and y index
            self.x = np.arange(0, self.dimx)
            self.y = np.arange(0, self.dimy)
            self.y, self.x = np.meshgrid(self.y, self.x)

            self.data = (twoD_Gaussian(self.x, self.y, 200, 200, 600, 40, 40,
                                       0, 10) +
                         (50*np.random.rand(self.dimx, self.dimy)).round())
        else:
            if path is None:
                self.path = self.conf.value(self.name+"/path")

            self.data = self.OpenF(fileOpen=self.path+'/'+file)

        self.dataOrg = self.data
        self.dataOrgScale = self.data

        self.xminR = 0
        self.xmaxR = self.dimx
        self.yminR = 0
        self.ymaxR = self.dimy

        self.shortcut()
        self.actionButton()
        imageOuverture = Image.open(self.icon+'LOA.png')
        imageOuverture = np.rot90(np.array (imageOuverture),3)
        self.imh.setImage(imageOuverture, autoLevels=True, autoDownsample=True)
        #self.Display(self.data)
        self.activateWindow()
        self.raise_()
        self.showNormal()

        if IS_LHC:
            is_valid_port = False
            port = 1423
            server = 1
            while not is_valid_port:
                try:
                    self.serv = ServerLHC(
                        name = f"Spectro {server}",
                        address = f"tcp://*:{port}",
                        freedom = 0,
                        device = DEVICE_CAMERA,
                        data = {}
                    )
                    is_valid_port = True
                except Exception as e:
                    print(f"Port {port} already taken, Error: {e}")
                    print(f"looking for next available port...")
                    port += 1
                    server += 1

            self.server_controller = ServerController()
            self.serv.start() # start the server thread

    def setup(self):
        # definition of all button

        TogOff = self.icon+'Toggle_Off.png'
        TogOn = self.icon+'Toggle_On.png'
        TogOff = pathlib.Path(TogOff)
        TogOff = pathlib.PurePosixPath(TogOff)
        TogOn = pathlib.Path(TogOn)
        TogOn = pathlib.PurePosixPath(TogOn)
        self.hboxBar = QHBoxLayout()

        self.toolBar = self.addToolBar('tools')
        self.toolBar.setMovable(False)
        menubar = self.menuBar()
        menubar.setNativeMenuBar(False)
        self.fileMenu = menubar.addMenu('&File')
        self.ImageMenu = menubar.addMenu('&Image')
        self.ProcessMenu = menubar.addMenu('&Process')
        self.AnalyseMenu = menubar.addMenu('&Analyse')
        self.AboutMenu = menubar.addMenu('&About')

        self.aboutAction = QAction(QtGui.QIcon(self.icon+"LOA.png'"),
                                   'About', self)
        
        self.AboutMenu.addAction(self.aboutAction)
        self.aboutAction.triggered.connect(
            lambda: self.open_widget(self.aboutWidget))

        self.updateAction = QAction(QtGui.QIcon(self.icon+"download.png"),
                                    'Check for update', self)

        self.AboutMenu.addAction(self.updateAction)
        self.updateAction.triggered.connect(self.checkUpdate)

        self.statusBar = QStatusBar()
        self.setContentsMargins(0, 0, 0, 0)

        self.setStatusBar(self.statusBar)

        self.vbox1 = QVBoxLayout()
        self.vbox1.setContentsMargins(0, 0, 0, 0)

        self.hbox0 = QHBoxLayout()
        self.hbox0.setContentsMargins(0, 0, 0, 0)
        self.vbox1.addLayout(self.hbox0)

        self.openAct = QAction(QtGui.QIcon(self.icon+"Open.png"),
                               'Open File', self)
        
        self.openAct.setShortcut('Ctrl+o')
        self.openAct.triggered.connect(self.OpenF)
        self.toolBar.addAction(self.openAct)
        self.fileMenu.addAction(self.openAct)

        self.stackAct = QAction(QtGui.QIcon(self.icon+"Open.png"),
                               'Create sum Image', self)
        
        self.stackAct.triggered.connect(self.StactF)
        
        self.fileMenu.addAction(self.stackAct)

        self.openActNewWin = QAction(QtGui.QIcon(self.icon+"Open.png"),
                                     'Open in new window', self)
        
        self.openActNewWin.triggered.connect(self.OpenFNewWin)
        self.fileMenu.addAction(self.openActNewWin)

        self.saveAct = QAction(QtGui.QIcon(self.icon+"disketteSave.png"),
                               'Save file', self)
        
        self.saveAct.setShortcut('Ctrl+s')
        self.saveAct.triggered.connect(self.SaveF)
        self.toolBar.addAction(self.saveAct)
        self.fileMenu.addAction(self.saveAct)

        self.checkBoxAutoSave = QAction(QtGui.QIcon(self.icon+"diskette.png"),
                                        'AutoSave Off', self)
        
        self.checkBoxAutoSave.setCheckable(True)
        self.checkBoxAutoSave.setChecked(False)

        self.checkBoxAutoSave.triggered.connect(self.autoSaveColor)
        self.toolBar.addAction(self.checkBoxAutoSave)
        self.fileMenu.addAction(self.checkBoxAutoSave)
        self.checkBoxAutoSave.toggled.connect(
            lambda checked: self.setToolButtonHighlight(self.checkBoxAutoSave, checked))
        self.setToolButtonHighlight(self.checkBoxAutoSave, self.checkBoxAutoSave.isChecked())

        self.optionAutoSaveAct = QAction(QtGui.QIcon(self.icon+"Settings.png"),
                                         'Options', self)
        self.optionAutoSaveAct.triggered.connect(
            lambda: self.open_widget(self.winOpt))
        
        self.toolBar.addAction(self.optionAutoSaveAct)
        self.fileMenu.addAction(self.optionAutoSaveAct)

        self.preferenceAct = QAction(QtGui.QIcon(self.icon+"pref.png"),
                                     'Preferences', self)
        
        self.preferenceAct.triggered.connect(
            lambda: self.open_widget(self.winPref))
        self.fileMenu.addAction(self.preferenceAct)
        
        self.historyAct = QAction(QtGui.QIcon(self.icon+"time.png"),
                                  '&History', self)
        
        self.historyAct.triggered.connect(
            lambda: self.open_widget(self.winHistory))
        
        self.fileMenu.addAction(self.historyAct)

        self.checkBoxPlot = QAction(QtGui.QIcon(self.icon+"target.png"),
                                    'Cross On (ctrl+b to block ctrl+d to unblock)', self)
                                    
        self.checkBoxPlot.setCheckable(True)
        self.checkBoxPlot.setChecked(False)
        self.checkBoxPlot.triggered.connect(self.PlotXY)
        self.toolBar.addAction(self.checkBoxPlot)
        self.AnalyseMenu.addAction(self.checkBoxPlot)

        self.maxGraphBox = QAction('Set Cross on the max', self)
        self.maxGraphBox.setCheckable(True)
        self.maxGraphBox.setChecked(False)
        self.maxGraphBox.triggered.connect(self.Maxcross)
        self.AnalyseMenu.addAction(self.maxGraphBox)

        self.cursorsBox = QAction('Cursors', self)
        self.cursorsBox.setCheckable(True)
        self.cursorsBox.setChecked(False)
        self.cursorsBox.triggered.connect(self.Cursors)
        self.AnalyseMenu.addAction(self.cursorsBox)

        self.label_CrossValue = QLabel()
        self.label_CrossValue.setStyleSheet("font:13pt")

        self.label_Cross = QLabel()
        # self.label_Cross.setMaximumHeight(20)
        self.label_Cross.setMaximumWidth(230)
        self.label_Cross.setStyleSheet("font:12pt")
        self.statusBar.addPermanentWidget(self.label_Cross)
        self.statusBar.addPermanentWidget(self.label_CrossValue)

        self.labelFileName = QLabel("File :")
        self.labelFileName.setStyleSheet("font:8pt;")
        self.labelFileName.setMinimumHeight(30)
        self.labelFileName.setMaximumWidth(40)

        self.fileName = QLabel()
        self.fileName.setStyleSheet("font:10pt")
        self.fileName.setMaximumHeight(30)
        self.fileName.setMaximumWidth(200000)
        self.fileName.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.statusBar.addWidget(self.labelFileName)
        self.statusBar.addWidget(self.fileName)

        self.labelFrameName = QLabel("Frame :")
        self.labelFrameName.setStyleSheet("font:6pt;")
        self.labelFrameName.setMinimumHeight(30)
        self.labelFrameName.setMaximumWidth(70)
        self.labelFrameName.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.frameName = QLabel()
        self.frameName.setStyleSheet("font:8pt")
        self.frameName.setMaximumHeight(30)
        self.frameName.setMaximumWidth(100)
        self.frameName.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.statusBar.addPermanentWidget(self.labelFrameName)
        self.statusBar.addPermanentWidget(self.frameName)

        self.ImgFrame = QToolButton(self)
        self.icondata1 = self.icon+"data1.png"
        self.icondata1 = pathlib.Path (self.icondata1)
        self.icondata1 = pathlib.PurePosixPath(self.icondata1)
        self.icondata2 = self.icon+"data2.png"
        self.icondata2 = pathlib.Path (self.icondata2)
        self.icondata2 = pathlib.PurePosixPath(self.icondata2)

        self.ImgFrame.setStyleSheet("QToolButton:!pressed{border-image: url(%s);background-color: transparent ;border-color: green;}""QToolButton:pressed{border-image: url(%s);background-color: gray ;border-color: gray}"%(self.icondata1,self.icondata2))
        self.statusBar.addPermanentWidget(self.ImgFrame)

        self.checkBoxScale = QAction(QtGui.QIcon(self.icon+"expand.png"),
                                      'Auto Scale on', self)
        
        self.checkBoxScale.setCheckable(True)
        self.checkBoxScale.setChecked(True)
        self.toolBar.addAction(self.checkBoxScale)
        self.ImageMenu.addAction(self.checkBoxScale)
        self.checkBoxScale.triggered.connect(self.checkBoxScaleImage)
        # toggled fires for both user clicks and programmatic setChecked(),
        # so the green highlight always stays in sync with the real state
        self.checkBoxScale.toggled.connect(
            lambda checked: self.setToolButtonHighlight(self.checkBoxScale, checked))
        self.setToolButtonHighlight(self.checkBoxScale, self.checkBoxScale.isChecked())

        # X axis in wavelength (nm) using the calibration of winLambda
        self.lambdaAct = QAction('λ', self)
        self.lambdaAct.setToolTip('X axis in wavelength (nm)')
        self.lambdaAct.setCheckable(True)
        self.lambdaAct.setChecked(False)
        self.ImageMenu.addAction(self.lambdaAct)
        self.lambdaAct.toggled.connect(self.lambdaChanged)
        # same option in the preferences window, kept in sync with the menu
        self.lambdaAct.toggled.connect(self.winPref.checkBoxLambda.setChecked)
        self.winPref.checkBoxLambda.toggled.connect(self.lambdaAct.setChecked)
        self.winPref.lambdaSettingBut.clicked.connect(
            lambda: self.open_widget(self.winLambda))

        self.lambdaSettingAct = QAction('Wavelength calibration', self)
        self.lambdaSettingAct.triggered.connect(
            lambda: self.open_widget(self.winLambda))
        self.ImageMenu.addAction(self.lambdaSettingAct)

        self.checkBoxColor = QAction(QtGui.QIcon(self.icon+"colors-icon.png"),
                                     'Color on', self)
        
        self.checkBoxColor.triggered.connect(self.Color)
        self.checkBoxColor.setCheckable(True)
        self.checkBoxColor.setChecked(True)
        self.toolBar.addAction(self.checkBoxColor)
        self.ImageMenu.addAction(self.checkBoxColor)

        self.checkBoxHist = QAction(QtGui.QIcon(self.icon+"colorBar.png"),
                                    'Show color Bar', self)
        
        self.checkBoxHist.setCheckable(True)
        self.checkBoxHist.setChecked(False)
        self.checkBoxHist.triggered.connect(self.HIST)
        self.ImageMenu.addAction(self.checkBoxHist)

        self.histoImageAction = QAction('Show Image Histogram', self)
        self.histoImageAction.setCheckable(True)
        self.histoImageAction.setChecked(False)
        self.histoImageAction.triggered.connect(self.ShowHistogramImage)
        self.ImageMenu.addAction(self.histoImageAction)

        self.checkBoxSetColorBarValue = QAction(
                                     'set color Bar value', self)
        self.colorBarWidgetValue = DialogColorBar(parent=self)
        self.checkBoxSetColorBarValue.triggered.connect(self.ColorBarSet)
        self.ImageMenu.addAction(self.checkBoxSetColorBarValue)

        self.menuColor = QMenu('&LookUp Table')
        # print(pg.colormap.listMaps('matplotlib'))
        self.menuColor.addAction('jet', self.Setcolor)
        self.menuColor.addAction('flame', self.Setcolor)
        self.menuColor.addAction('thermal', self.Setcolor)
        self.menuColor.addAction('yellowy', self.Setcolor)
        self.menuColor.addAction('bipolar', self.Setcolor)
        self.menuColor.addAction('spectrum', self.Setcolor)
        self.menuColor.addAction('cyclic', self.Setcolor)
        self.menuColor.addAction('viridis', self.Setcolor)
        self.menuColor.addAction('inferno', self.Setcolor)
        self.menuColor.addAction('plasma', self.Setcolor)
        self.menuColor.addAction('magma', self.Setcolor)

        # self.ColorBox.setMenu(menuColor)
        self.ImageMenu.addMenu(self.menuColor)

        self.checkBoxBg = QAction(QtGui.QIcon(self.icon+"user.png"),'Background Substraction On', self)
        self.checkBoxBg.setCheckable(True)
        self.checkBoxBg.setChecked(False)
        self.ImageMenu.addAction(self.checkBoxBg)
        self.toolBar.addAction(self.checkBoxBg)
        self.checkBoxBg.triggered.connect(self.BackgroundF)
        self.checkBoxBg.toggled.connect(
            lambda checked: self.setToolButtonHighlight(self.checkBoxBg, checked))
        self.setToolButtonHighlight(self.checkBoxBg, self.checkBoxBg.isChecked())
        # streaming
        self.checkBoxStream = QAction(QtGui.QIcon(self.icon+"antennaOff.png"),'Streaming Off', self)
        self.checkBoxStream.setCheckable(True)
        self.checkBoxStream.setChecked(False)
        self.ImageMenu.addAction(self.checkBoxStream)
        self.toolBar.addAction(self.checkBoxStream)
        self.checkBoxStream.triggered.connect(self.StreamingIcon)
        self.checkBoxStream.triggered.connect(self.Streaming)

        if self.encercled:
            self.energyBox = QAction(QtGui.QIcon(self.icon+"coin.png"),
                                     'Energy Encercled', self)
            
            self.energyBox.setShortcut('Ctrl+e')
            self.AnalyseMenu.addAction(self.energyBox)
            self.energyBox.triggered.connect(self.Energ)

        self.cropBox = QAction(QtGui.QIcon(self.icon+"yin-yang.png"),
                               'Crop Windows', self)
        
        self.AnalyseMenu.addAction(self.cropBox)
        self.cropBox.triggered.connect(self.Crop)

        if self.spectro is True:

            # self.InputEAct=QAction(QtGui.QIcon(self.icon+"pref.png"),
            #                          'Input Electrons', self)
        
            # self.InputEAct.triggered.connect(
            #     lambda: self.open_widget(self.winInputE))

            # self.fileMenu.addAction(self.InputEAct)

            self.spectroBox = QAction(QtGui.QIcon(self.icon+"yin-yang.png"),
                                   'Spectro Windows', self)
        
            self.AnalyseMenu.addAction(self.spectroBox)
            self.spectroBox.triggered.connect(self.spectroFunct)

        if self.math is True:
            self.mathButton = QAction(QtGui.QIcon(self.icon + "math.png"),
                                      'Math', self)
            
            self.mathButton.triggered.connect(
                lambda: self.open_widget(self.winMath))
            
            self.ProcessMenu.addAction(self.mathButton)
            self.winMath.emitApply.connect(self.newDataReceived)

        self.paletteupButton = QAction(QtGui.QIcon(self.icon+"user.png"),
                                       'Brightness +', self)
        
        self.ProcessMenu.addAction(self.paletteupButton)
        self.paletteupButton.triggered.connect(self.paletteup)

        self.palettedownButton = QAction(QtGui.QIcon(self.icon+"userM.png"),
                                         'Brightness -', self)
        
        self.ProcessMenu.addAction(self.palettedownButton)
        self.palettedownButton.triggered.connect(self.palettedown)

        self.paletteautoButton = QAction(QtGui.QIcon(self.icon+"robotics.png"),
                                         'Brightness auto ', self)
        
        self.ProcessMenu.addAction(self.paletteautoButton)
        self.paletteautoButton.triggered.connect(self.paletteauto)

        self.contrastButton = QAction(QtGui.QIcon(self.icon+"ying-yang.png"),
                                      'Contrast 5%-95%', self)
        
        self.ProcessMenu.addAction(self.contrastButton)
        self.contrastButton.triggered.connect(self.contrast)

        if self.winFilter is True:
            self.menuFilter = QMenu('&Filters')
            self.menuFilter.addAction('&Gaussian', self.Gauss)
            self.menuFilter.addAction('&Median', self.Median)
            self.menuFilter.addAction('&Threshold', self.Threshold)
            self.menuFilter.addAction('&Origin', self.Orig)
            self.ProcessMenu.addMenu(self.menuFilter)

        self.removeHP = QAction('Hot Pixel Removed On', self)
        self.removeHP.setCheckable(True)
        self.removeHP.setChecked(False)
        self.ProcessMenu.addAction(self.removeHP)

        if self.plot3d is True:
            self.box3d = QPushButton('3D', self)
            self.toolBar.addWidget(self.box3d)

        if self.meas is True :
            self.MeasButton = QAction(QtGui.QIcon(self.icon+"laptop.png"),
                                      'Measure', self)

            self.MeasButton.setShortcut('ctrl+m')
            self.MeasButton.triggered.connect(self.Measurement)
            self.AnalyseMenu.addAction(self.MeasButton)

            self.addSquareButton = QAction(QtGui.QIcon(self.icon+"rectangle.png"),
                                           'Add measurement Square', self)
            self.addSquareButton.triggered.connect(self.addMeasROI)
            self.AnalyseMenu.addAction(self.addSquareButton)

        if self.fft is True:
            self.fftButton = QAction('FFT', self)
            self.AnalyseMenu.addAction(self.fftButton)
            self.fftButton.triggered.connect(self.fftTransform)

        self.PointingButton = QAction(QtGui.QIcon(self.icon+"recycle.png"),
                                      'Pointing', self)
        
        self.PointingButton.triggered.connect(self.Pointing)
        self.AnalyseMenu.addAction(self.PointingButton)

        self.ZoomRectButton = QAction(QtGui.QIcon(self.icon+"loupe.png"),
                                      'Zoom', self)
        
        self.ZoomRectButton.triggered.connect(self.zoomRectAct)
        self.toolBar.addAction(self.ZoomRectButton)

        self.ligneButton = QAction(QtGui.QIcon(self.icon+"line.png"),
                                   'add  Line', self)
        self.ligneButton.setCheckable(True)
        self.toolBar.addAction(self.ligneButton)

        self.rectangleButton = QAction(QtGui.QIcon(self.icon+"rectangle.png"),
                                       'add Rectangle', self)
        self.rectangleButton.setCheckable(True)
        self.toolBar.addAction(self.rectangleButton)

        self.circleButton = QAction(QtGui.QIcon(self.icon+"Red_circle.png"),
                                    'add  Cercle', self)
        self.circleButton.setCheckable(True)
        self.toolBar.addAction(self.circleButton)

        self.pentaButton = QAction(QtGui.QIcon(self.icon+"pentagon.png"),
                                   'add  Pentagon', self)
        self.pentaButton.setCheckable(True)
        self.toolBar.addAction(self.pentaButton)


        self.snapBgButton = QAction(QtGui.QIcon(self.icon+"snapBackground.png"), 
                                    "snap background", self)
        self.toolBar.addAction(self.snapBgButton)
        self.snapBgButton.triggered.connect(self.snapAct)

        self.PlotButton = QAction(QtGui.QIcon(self.icon+"analytics.png"),
                                  'Plot Profile', self)
        self.PlotButton.triggered.connect(self.CUT)
        self.PlotButton.setShortcut("ctrl+k")
        self.AnalyseMenu.addAction(self.PlotButton)

        self.showMaxButton = QAction('Show max', self)
        self.showMaxButton.triggered.connect(self.ZoomMAX)
        self.winZoomMax = ZOOM()
        self.AnalyseMenu.addAction(self.showMaxButton)

        self.flipButton = QAction(QtGui.QIcon(self.icon+"fliphorizontal.png"),
                                  'Flip Horizontally', self)
        self.flipButton.setCheckable(True)
        self.flipButton.setChecked(False)
        self.flipButton.triggered.connect(self.flipAct)
        self.ImageMenu.addAction(self.flipButton)

        self.flipButtonVert = QAction(QtGui.QIcon(self.icon+"flipvertical.png"),
                                      'Flip Horizontally', self)
        self.flipButtonVert.setCheckable(True)
        self.flipButtonVert.setChecked(False)
        self.ImageMenu.addAction(self.flipButtonVert)
        self.flipButtonVert.triggered.connect(self.flipVertAct)

        self.vbox2 = QVBoxLayout()

        self.winImage = pg.GraphicsLayoutWidget()
        self.winImage.setContentsMargins(0, 0, 0, 0)
        self.winImage.setAspectLocked(True)
        self.winImage.setSizePolicy(QSizePolicy.Policy.Expanding,
                                    QSizePolicy.Policy.Expanding)
        self.winImage.ci.setContentsMargins(0, 0, 0, 0)
        self.vbox2.addWidget(self.winImage)
        self.vbox2.setContentsMargins(0, 0, 0, 0)

        # Image principale, placée en haut à droite de la grille (row=0, col=1)
        self.p1 = self.winImage.addPlot(row=0, col=1, axisItems={'bottom': CalibAxisItem(orientation='bottom')})
        self.imh = pg.ImageItem()
        self.axeX = self.p1.getAxis('bottom')
        self.axeY = self.p1.getAxis('left')
        self.p1.addItem(self.imh)
        self.p1.setMouseEnabled(x=False, y=False)
        self.p1.setContentsMargins(0, 0, 0, 0)

        self.p1.setAspectLocked(True, ratio=1)
        self.p1.showAxis('right', show=False)
        self.p1.showAxis('top', show=False)
        self.p1.showAxis('left', show=False)
        self.p1.showAxis('bottom', show=False)

        # Coupe verticale (profil selon Y) : à gauche de l'image, avec son
        # axe Y lié à celui de l'image (zoom/pan synchronisés
        # automatiquement, plus besoin de faire suivre le zoom manuellement).
        # Axe des valeurs inversé pour que 0 soit contre l'image et que
        # l'intensité grandisse en s'en éloignant (vers la gauche).
        self.pProfileLeft = self.winImage.addPlot(row=0, col=0)
        self.pProfileLeft.setYLink(self.p1)
        self.pProfileLeft.setMouseEnabled(x=False, y=False)
        self.pProfileLeft.showAxis('bottom', show=False)
        self.pProfileLeft.showAxis('left', show=False)
        self.pProfileLeft.invertX(True)
        self.pProfileLeft.hide()  # affiché seulement si "Cross Section" est coché

        # Coupe horizontale (profil selon X)
        # 0 soit contre l'image et que l'intensité grandisse vers le bas.
        self.pProfileBottom = self.winImage.addPlot(row=1, col=1)
        self.pProfileBottom.setXLink(self.p1)
        self.pProfileBottom.setMouseEnabled(x=False, y=False)
        self.pProfileBottom.showAxis('bottom', show=False)
        self.pProfileBottom.showAxis('left', show=False)
        self.pProfileBottom.invertY(True)
        self.pProfileBottom.hide()

        # L'état initial est "coupe non affichée" : on retire tout de suite
 
        self.winImage.removeItem(self.pProfileLeft)
        self.winImage.removeItem(self.pProfileBottom)
        self.winImage.ci.layout.setColumnStretchFactor(0, 0)
        self.winImage.ci.layout.setColumnStretchFactor(1, 1)
        self.winImage.ci.layout.setRowStretchFactor(0, 1)
        self.winImage.ci.layout.setRowStretchFactor(1, 0)

        if self.bloqKeyboard is True:  # cross : fixed (red) or not (yellow) 
            self.vLine = pg.InfiniteLine(angle=90, movable=False, pen='r')  
            self.hLine = pg.InfiniteLine(angle=0, movable=False, pen='r')
        else:
            self.vLine = pg.InfiniteLine(angle=90, movable=False, pen='y')
            self.hLine = pg.InfiniteLine(angle=0, movable=False, pen='y')

        self.xc = int(self.conf.value(self.name+"/xc"))
        self.yc = int(self.conf.value(self.name+"/yc"))
        self.rx = int(self.conf.value(self.name+"/rx"))
        self.ry = int(self.conf.value(self.name+"/ry"))
        self.vLine.setPos(self.xc)
        self.hLine.setPos(self.yc)

        # cross for the max
        self.vLineCrossMax = pg.InfiniteLine(angle=90, movable=False, pen='g')
        self.hLineCrossMax = pg.InfiniteLine(angle=0, movable=False, pen='g')
        self.labelCmax = pg.TextItem(angle=0)

        # two movable cursors
        self.cursor1 = pg.TargetItem(pos=(self.xc-50, self.yc), pen='c',
                                     movable=True, label='1',
                                     labelOpts={'color': 'c'})
        self.cursor2 = pg.TargetItem(pos=(self.xc+50, self.yc), pen='m',
                                     movable=True, label='2',
                                     labelOpts={'color': 'm'})
        self.labelCursor1 = pg.TextItem(angle=0, color='c')
        self.labelCursor2 = pg.TextItem(angle=0, color='m')
        self.labelCursors = pg.TextItem(angle=0, color='w')

        # several independent measurement squares can be added
        self.measROIs = []
        self.activeMeasROI = None
        self.measROICounter = 0

        self.ro1 = pg.EllipseROI([self.xc, self.yc], [self.rx, self.ry],
                                 pen='r', movable=False)
        self.ro1.setPos([self.xc-(self.rx/2), self.yc-(self.ry/2)])

        self.roiFluence = pg.EllipseROI([self.xc, self.yc], [self.rx, self.ry],
                                        pen='b', movable=True)
        self.roiFluence.setPos([self.xc-(self.rx/2), self.yc-(self.ry/2)])

        # text for fwhm
        self.textX = pg.TextItem(angle=-90, color='w', anchor=(0.5, 0.5))
        self.textY = pg.TextItem(angle=0, color='w', anchor=(0.5, 0.5))
        self.pProfileLeft.addItem(self.textX)
        self.pProfileBottom.addItem(self.textY)

        # histogram
        self.hist = pg.HistogramLUTItem()
        self.hist.setImageItem(self.imh)
        self.hist.autoHistogramRange()
        self.hist.gradient.loadPreset('flame')
        
        #  Courbes de coupe (profils), chacune dans son propre graphe dédié
        self.curve2 = self.pProfileLeft.plot(pen='y')  # profil vertical (coupeX vs yyy)
        self.curve3 = self.pProfileBottom.plot(pen='y')    # profil horizontal (xxx vs coupeY)

        # slider to open multi file
        self.sliderImage = QSlider(Qt.Orientation.Horizontal)
        self.sliderImage.setEnabled(False)
        self.vbox2.addWidget(self.sliderImage)

        hMainLayout = QHBoxLayout()
        
        if self.aff == 'right': 
            hMainLayout.addLayout(self.vbox2)
            hMainLayout.addLayout(self.vbox1)
        if self.aff == 'left':
            hMainLayout.addLayout(self.vbox1)
            hMainLayout.addLayout(self.vbox2)

        hMainLayout.setContentsMargins(1, 1, 1, 1)
        MainWidget = QFrame()

        if self.color is not None:
            # to set a differents color of the windows 
            print("")
            #self.winImage.setStyleSheet("border : 3px solid  %s"  self.color)

        MainWidget.setLayout(hMainLayout)
        self.setCentralWidget(MainWidget)
        
        # ROI definition
        # couleur/épaisseur de la ligne : modifiables via un clic droit,
        # conservées quand la ligne est recréée
        self.lineColor = QtGui.QColor('hotpink')
        self.lineWidth = 2
        self.plotLine = pg.LineSegmentROI(positions=((0, 200), (200, 200)),
                                          movable=True, angle=0,
                                          pen=pg.mkPen(self.lineColor, width=self.lineWidth))
        self.textLineLength = pg.TextItem(angle=0, color=self.lineColor, anchor=(0.5, 1))
        # longueur/angle cachés par défaut : affichables via un clic droit
        self.showLineInfo = False

        self.plotRect = pg.RectROI([self.xc, self.yc], [4*self.rx, self.ry],
                                   pen='g')
        self.plotCercle = pg.CircleROI([self.xc, self.yc], [80, 80], pen='g')
        self.plotPentagon = pg.PolyLineROI([[self.xc, self.yc], [5*self.rx, 2*self.ry], [4*self.rx, 4*self.ry], [3*self.rx, 6*self.ry]], closed=True, pos=[80, 80], pen='g')
        self.plotRectZoom = pg.RectROI([self.xc, self.yc],
                                       [4*self.rx, self.ry],
                                       pen='w')
        
        self.plotRectZoom.addScaleHandle((0, 0), center=(1, 1))

    def actionButton(self):
        # action of button
        self.ro1.sigRegionChangeFinished.connect(self.roiChanged)
        self.ligneButton.triggered.connect(self.LIGNE)
        self.rectangleButton.triggered.connect(self.Rectangle)
        self.circleButton.triggered.connect(self.CERCLE)
        self.pentaButton.triggered.connect(self.PENTAGON)

        self.plotLine.sigRegionChangeFinished.connect(self.LigneChanged)
        self.plotRect.sigRegionChangeFinished.connect(self.RectChanged)
        self.plotCercle.sigRegionChangeFinished.connect(self.CercChanged)
        self.plotPentagon.sigRegionChangeFinished.connect(self.PentaChanged)

        self.cursor1.sigPositionChanged.connect(self.CursorsChanged)
        self.cursor2.sigPositionChanged.connect(self.CursorsChanged)

        # if self.plot3D is True:
        #     self.box3d.clicked.connect(self.Graph3D)

        self.winPref.closeEventVar.connect(self.ScaleImg)
        self.winPref.checkBoxRoiCross.toggled.connect(self.setRoiCross)
        self.winLambda.signalChange.connect(self.lambdaChanged)

        self.sliderImage.valueChanged.connect(self.SliderImgFct)
        # self.dockImage.topLevelChanged.connect(self.fullScreen)
        self.roiFluence.sigRegionChangeFinished.connect(self.fluenceFct)
        
        if self.parent is not None:
            #  to display a image when receive parent signal
            self.parent.signalData.connect(self.newDataReceived)

    def fullScreen(self):
        if self.fullscreen is False:
            self.fullscreen = True
            self.dockImage.showMaximized()
        else:
            self.fullscreen = False
            self.dockImage.showNormal()

    def shortcut(self):
        # keyboard shortcut

        self.shortcutPu = QShortcut(QtGui.QKeySequence("+"), self)
        self.shortcutPu.activated.connect(self.paletteup)
        self.shortcutPu.setContext(Qt.ShortcutContext(3))
        # 3: The shortcut is active when its parent widget, 
        # or any of its children has focus. default O The shortcut is active 
        # when its parent widget has focus.
        self.shortcutPd = QtGui.QShortcut(QtGui.QKeySequence("-"), self)
        self.shortcutPd.activated.connect(self.palettedown)
        self.shortcutPd.setContext(Qt.ShortcutContext(3))

        self.shortcutBloq = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+b"), self)
        self.shortcutBloq.activated.connect(self.bloquer)
        self.shortcutBloq.setContext(Qt.ShortcutContext(3))

        self.shortcutDebloq = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+d"),
                                              self)
        self.shortcutDebloq.activated.connect(self.debloquer)
        self.shortcutDebloq.setContext(Qt.ShortcutContext(3))

        # mousse action:
        self.proxy = pg.SignalProxy(self.p1.scene().sigMouseMoved,
                                    rateLimit=60, slot=self.mouseMoved)
        self.p1.scene().sigMouseClicked.connect(self.mouseClick)
        self.vb = self.p1.vb

    def Energ(self):
        '''open windget for calculated encercled energy 
        and plot it vs shoot number
        '''
        self.open_widget(self.winEncercled)
        self.winEncercled.Display(self.data)

    def LIGNE(self):
        '''plot a line
        '''
        try:
            self.p1.removeItem(self.plotRect)
            self.p1.removeItem(self.plotCercle)
            self.p1.removeItem(self.plotPentagon)
        except Exception:
            pass

        if self.ite == 'line':
            self.uncheckPolygones()
            self.p1.removeItem(self.plotLine)
            self.p1.removeItem(self.textLineLength)
            self.ite = None
        else:
            self.uncheckPolygones()
            self.ligneButton.setChecked(True)
            self.ite = 'line'
            # Positionner la ligne dans la zone visible
            if self.plotRectZoomEtat == "ZoomOut":
                centerX = (self.xZoomMin + self.xZoomMax) / 2
                centerY = (self.yZoomMin + self.yZoomMax) / 2
                size = (self.xZoomMax - self.xZoomMin) / 4
                pos1 = (centerX - size, centerY)
                pos2 = (centerX + size, centerY)
            else:
                pos1 = (self.dimx/4, self.dimy/2)
                pos2 = (3*self.dimx/4, self.dimy/2)
            
            # Recréer la ligne avec les bonnes positions
            self.plotLine = pg.LineSegmentROI(positions=(pos1, pos2),
                                            movable=True,
                                            pen=pg.mkPen(self.lineColor, width=self.lineWidth))
            self.plotLine.sigRegionChangeFinished.connect(self.LigneChanged)
            self.p1.addItem(self.plotLine)
            self._setupLineMenu()
            if self.showLineInfo:
                self.p1.addItem(self.textLineLength)

            self.LigneChanged()

    def _setupLineMenu(self):
        '''ajoute au clic droit sur la ligne un item "Afficher
        longueur/angle" (coché/décoché selon self.showLineInfo)
        '''
        menu = self.plotLine.getMenu()
        # par défaut, pyqtgraph n'active le clic droit (contextMenuEvent)
        # que si l'ROI est removable=True, ou si son menu a déjà plus d'un
        # item : ici la ligne n'est pas removable et n'a qu'un seul item
        # custom, donc on force l'activation explicitement
        self.plotLine.contextMenuEnabled = lambda: True
        self.lineInfoAction = QAction('Afficher longueur/angle', menu)
        self.lineInfoAction.setCheckable(True)
        self.lineInfoAction.setChecked(self.showLineInfo)
        self.lineInfoAction.toggled.connect(self.toggleLineInfo)
        menu.addAction(self.lineInfoAction)

        menu.addSeparator()
        colorAction = QAction('Couleur de la ligne...', menu)
        colorAction.triggered.connect(self.chooseLineColor)
        menu.addAction(colorAction)

        widthMenu = menu.addMenu('Épaisseur')
        widthGroup = QActionGroup(widthMenu)
        widthGroup.setExclusive(True)
        for w in (1, 2, 3, 4, 5, 6, 8):
            act = QAction(f'{w} px', widthMenu)
            act.setCheckable(True)
            act.setChecked(w == self.lineWidth)
            act.triggered.connect(lambda checked, w=w: self.setLineWidth(w))
            widthGroup.addAction(act)
            widthMenu.addAction(act)
        # garder une référence : sinon le groupe peut être détruit par Python
        self.lineWidthGroup = widthGroup

    def chooseLineColor(self):
        '''ouvre le sélecteur de couleur pour la ligne (clic droit)
        '''
        color = QColorDialog.getColor(self.lineColor, self, 'Couleur de la ligne')
        if color.isValid():
            self.lineColor = color
            self._applyLinePen()

    def setLineWidth(self, width):
        self.lineWidth = width
        self._applyLinePen()

    def _applyLinePen(self):
        '''applique couleur/épaisseur à la ligne et au texte longueur/angle
        '''
        self.plotLine.setPen(pg.mkPen(self.lineColor, width=self.lineWidth))
        self.textLineLength.setColor(self.lineColor)

    def toggleLineInfo(self, checked):
        self.showLineInfo = checked
        if checked:
            self.p1.addItem(self.textLineLength)
            self.LigneChanged()
        else:
            try:
                self.p1.removeItem(self.textLineLength)
            except Exception:
                pass

    def LigneChanged(self):
        '''Take line ROI
        '''

        if self.plotLine.pos()[0] < 0:
            self.plotLine.setPos([0, self.plotLine.pos()[1]])

        if self.plotRect.pos()[1] < 0:

            self.plotRect.setPos([self.plotRect.pos()[0], 0])

        self.cut = self.plotLine.getArrayRegion(self.data, self.imh)

        self.linePoints = self.plotLine.listPoints()
        self.lineXo = self.linePoints[0][0]
        self.lineYo = self.linePoints[0][1]
        self.lineXf = self.linePoints[1][0]
        self.lineYf = self.linePoints[1][1]

        # angle par rapport à l'axe X, en pixels (indépendant de l'unité
        angleDeg = np.degrees(np.arctan2(self.lineYf-self.lineYo, self.lineXf-self.lineXo))

        if self.lambdaAct.isChecked():
            # abscissa = wavelength of the x position of each point of the line
            self.absiLine = self.winLambda.toLambda(np.linspace(self.lineXo, self.lineXf, self.cut.size))
            deltaLambda = abs(self.winLambda.slope*(self.lineXf-self.lineXo))
            self.textLineLength.setText(f'Δλ = {round(deltaLambda, 2)} nm\nangle = {round(angleDeg, 1)} °')
        elif self.winPref.checkBoxAxeScale.isChecked() == 1:
            # longueur en micron
            lineLength = (self.winPref.stepX**2*(self.lineXo-self.lineXf)**2 +
                          self.winPref.stepY**2*(self.lineYo-self.lineYf)**2)**0.5

            step = lineLength/self.cut.size
            self.absiLine = np.arange(0, (self.cut.size)*step, step)
            self.textLineLength.setText(f'L = {round(lineLength, 2)} um\nangle = {round(angleDeg, 1)} °')
        else:
            lineLength = ((self.lineXf-self.lineXo)**2 + (self.lineYf-self.lineYo)**2)**0.5
            self.textLineLength.setText(f'L = {round(lineLength, 1)} px\nangle = {round(angleDeg, 1)} °')

        self.textLineLength.setPos((self.lineXo+self.lineXf)/2, (self.lineYo+self.lineYf)/2)

    def Rectangle(self):
        try:
            self.p1.removeItem(self.plotLine)
            self.p1.removeItem(self.textLineLength)
            self.p1.removeItem(self.plotCercle)
            self.p1.removeItem(self.plotPentagon)
        except Exception:
            pass

        if self.ite == 'rect':
            self.uncheckPolygones()
            self.p1.removeItem(self.plotRect)
            self.ite = None
        else:
            self.uncheckPolygones()
            self.rectangleButton.setChecked(True)
            self.ite = 'rect'
            self.p1.addItem(self.plotRect)
            if self.plotRectZoomEtat == "ZoomOut":
                centerX = (self.xZoomMin + self.xZoomMax) / 2
                centerY = (self.yZoomMin + self.yZoomMax) / 2
                sizeX = (self.xZoomMax - self.xZoomMin) / 3
                sizeY = (self.yZoomMax - self.yZoomMin) / 3
                self.plotRect.setSize([sizeX, sizeY])
                self.plotRect.setPos([centerX - sizeX/2, centerY - sizeY/2])
            else:
                self.plotRect.setPos([self.dimx/2, self.dimy/2])
    
    def uncheckPolygones(self):
        """
        function made to visually uncheck the QAction related of the polygones
        (rectangle, circle, and pentagon) on the tool bar.
        """
        self.rectangleButton.setChecked(False)
        self.circleButton.setChecked(False)
        self.pentaButton.setChecked(False)
        self.ligneButton.setChecked(False)

    def RectChanged(self):
        '''Take ROI
        '''
        self.cut = (self.plotRect.getArrayRegion(self.data, self.imh))
        self.xini = self.plotRect.pos()[0]
        self.yini = self.plotRect.pos()[1]
        if self.winPref.plotRectOpt.currentIndex() == 0:
            self.cut1 = self.cut.mean(axis=1)
        else:
            self.cut1 = self.cut.sum(axis=1)

        # Rectangle stay inside view
        if self.plotRect.pos()[0] < 0:
            self.plotRect.setPos([0, self.plotRect.pos()[1]])

        if self.plotRect.pos()[0]+self.plotRect.size()[0] > self.dimx:
            x = self.plotRect.pos()[0]
            y = self.plotRect.pos()[1]
            sizex = self.dimx-self.plotRect.pos()[0]
            sizey = self.plotRect.size()[1]
            self.plotRect.setSize([sizex, sizey], update=False)
            self.plotRect.setPos([x, y])

        if self.plotRect.pos()[1]+self.plotRect.size()[1] > self.dimy:
            x = self.plotRect.pos()[0]
            y = self.plotRect.pos()[1]
            sizex = self.plotRect.size()[0]
            sizey = self.dimy-self.plotRect.pos()[1]
            self.plotRect.setSize([sizex, sizey], update=False)
            self.plotRect.setPos([x, y])

        if self.plotRect.pos()[1] < 0:
            self.plotRect.setPos([self.plotRect.pos()[0], 0])

        self.CropChanged()

    def CERCLE(self):
        if self.ite == 'cercle':
            self.uncheckPolygones()
            self.p1.removeItem(self.plotCercle)
            self.ite = None
        else:
            self.uncheckPolygones()
            self.circleButton.setChecked(True)
            self.ite = 'cercle'
            self.p1.addItem(self.plotCercle)
            if self.plotRectZoomEtat == "ZoomOut":
                centerX = (self.xZoomMin + self.xZoomMax) / 2
                centerY = (self.yZoomMin + self.yZoomMax) / 2
                size = min(self.xZoomMax - self.xZoomMin, self.yZoomMax - self.yZoomMin) / 3
                self.plotCercle.setSize([size, size])
                self.plotCercle.setPos([centerX - size/2, centerY - size/2])
            else:
                self.plotCercle.setPos([self.dimx/2, self.dimy/2])
            
        try:
            self.p1.removeItem(self.plotRect)
            self.p1.removeItem(self.plotLine)
            self.p1.removeItem(self.textLineLength)
            self.p1.removeItem(self.plotPentagon)
        except Exception:
            pass

    def CercChanged(self):
        '''take ROIc
        '''
        self.cut = (self.plotCercle.getArrayRegion(self.data, self.imh))
        self.xini = self.plotCercle.pos()[0]
        self.yini = self.plotCercle.pos()[1]
        self.cut1 = self.cut.mean(axis=1)
        self.CropChanged()

    def PENTAGON(self):
        try:
            self.p1.removeItem(self.plotRect)
            self.p1.removeItem(self.plotLine)
            self.p1.removeItem(self.textLineLength)
            self.p1.removeItem(self.plotCercle)
        except Exception:
            pass

        if self.ite == 'pentagon':
            self.uncheckPolygones()
            self.p1.removeItem(self.plotPentagon)
            self.ite = None
        else:
            self.uncheckPolygones()
            self.pentaButton.setChecked(True)
            self.ite = 'pentagon'
            self.p1.addItem(self.plotPentagon)
        # Positionner le pentagone dans la zone visible
            if self.plotRectZoomEtat == "ZoomOut":
                centerX = (self.xZoomMin + self.xZoomMax) / 2
                centerY = (self.yZoomMin + self.yZoomMax) / 2
                size = min(self.xZoomMax - self.xZoomMin, self.yZoomMax - self.yZoomMin) / 4
                self.plotPentagon.setPos([centerX - size, centerY - size])
            else:
                self.plotPentagon.setPos([self.dimx/2, self.dimy/2])
            
    def PentaChanged(self):
        self.cut = (self.plotPentagon.getArrayRegion(self.data, self.imh))
        self.cut1 = self.cut.mean(axis=1)
        self.xini = self.plotPentagon.pos()[0]
        self.yini = self.plotPentagon.pos()[1]
        self.CropChanged()

    def CUT(self):
        # plot on a separated widget the ROI plot profile
        # bottom label of the plot : '' to erase a previous 'λ (nm)'
        self.signalTrans['label'] = 'λ (nm)' if self.lambdaAct.isChecked() else ''
        if self.ite == 'line':
            self.signalTrans['data'] = self.cut
            self.open_widget(self.winCoupe)

            if self.lambdaAct.isChecked() or self.winPref.checkBoxAxeScale.isChecked() == 1:
                self.signalTrans['axis'] = self.absiLine
                self.signalPlot.emit(self.signalTrans)
                # self.winCoupe.PLOT(self.cut,axis = self.absiLine)
            else:
                # self.winCoupe.PLOT(self.cut)#,symbol = False)
                self.signalTrans['axis'] = None
                self.signalPlot.emit(self.signalTrans)

        if self.ite == 'rect':
            self.signalTrans['data'] = self.cut1
            if self.lambdaAct.isChecked():
                self.signalTrans['axis'] = self.winLambda.toLambda(self.xini + np.arange(len(self.cut1)))
            else:
                self.signalTrans['axis'] = None
            self.open_widget(self.winCoupe)
            # self.winCoupe.PLOT(self.cut1)#,symbol = False)
            self.signalPlot.emit(self.signalTrans)


    def snapAct(self):
        self.pathAutoSave = str(self.conf.value(self.name+'/pathAutoSave'))
        
        if not self.winOpt.isPathFileChanged: # if the name has not been changed since last restart
            if not self.snapSaveWarningShowed: # if the warning did not have already been by pass
                self.snapSaveWarningShowed = True
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setText("You did not change the saving path since last restart:")
                msg.setInformativeText(f"The backgound will be saved following the path:\n\n'{self.pathAutoSave}'.")
                msg.setWindowTitle("Snap Background Warning ...")
                msg.setWindowFlags(QtCore.Qt.WindowType.WindowStaysOnTopHint)
                msg.setStandardButtons(QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Save)
                answer = msg.exec()
                if answer == QMessageBox.StandardButton.Cancel:
                    self.snapSaveWarningShowed = False
                    return
        self.numSnapbg += 1
        date = time.strftime("%Y_%m_%d_%H_%M_%S")
        fileName = "snap_background"
        if self.winOpt.checkBoxDate.isChecked():  # add the date
            # nomFichier = str(str(self.pathAutoSave) + '/' + self.fileNameSave + '_' + num+'_' + date)
            nomFichier = f"{self.pathAutoSave}/{fileName}_{self.numSnapbg}_{date}"
        else:
            # nomFichier = str(str(self.pathAutoSave) + '/' + self.fileNameSave + '_'+num)
            nomFichier = f"{self.pathAutoSave}/{fileName}_{self.numSnapbg}"
            #print(nomFichier)
            
        print(nomFichier, 'saved')
        if self.winOpt.checkBoxTiff.isChecked():  # save as tiff
            self.dataS = np.rot90(self.data, 1)
            img_PIL = Image.fromarray(self.dataS)
            ext = "TIFF"
            img_PIL.save(str(nomFichier) + f'.{ext}', format=ext)
        else:
            ext = "txt"
            np.savetxt(str(nomFichier)+f'.{ext}', self.data)

        self.winOpt.loadBg(nomFichier + f'.{ext}')


    # def Graph3D (self):

    #     self.open_widget(self.Widget3D)
    #     self.Widget3D.Plot3D(self.data)

    def _newMeasWindow(self):
        '''create a standalone MEAS window for one measurement square.
        It must NOT stay wired to the shared signalMeas broadcast (MEAS
        auto-connects to it in its own setup()) : otherwise every square
        window would display every other square's measurement too.
        Each square window is instead fed directly, see updateMeasROI().
        '''
        if getattr(self, 'motRSAI', False):
            win = MEAS(parent=self, conf=self.conf, name=self.name, motRSAI=self.motRSAI)
        elif getattr(self, 'motA2V', False):
            win = MEAS(parent=self, conf=self.conf, name=self.name, motA2V=self.motA2V)
        else:
            win = MEAS(parent=self, conf=self.conf, name=self.name)
        try:
            self.signalMeas.disconnect(win.Display)
        except Exception:
            pass
        return win

    def addMeasROI(self):
        '''add one more independent measurement square on top of the
        image, each with its own dedicated Measurement window (titled
        and labelled with the square's name/color), opened right away
        and kept live on every new acquisition - entirely separate from
        ctrl+M / Measurement, which stays dedicated to the classic
        rect/circle/pentagon tool and the single winM window as before.
        Each square can be dragged/resized on its own ; clicking or
        moving one makes it the "active" square (highlighted with a
        thicker outline, cosmetic only).
        Right-click on a square shows "Remove ROI" to delete just that
        one (built-in pyqtgraph behaviour, removable=True).
        '''
        # 'g' (green) is excluded : it's already the color of the classic
        # rectangle/circle/pentagon ROI tool, reusing it here would make
        # the first square indistinguishable from that one
        colors = ['c', 'm', 'y', 'r', 'b', 'orange']
        color = colors[len(self.measROIs) % len(colors)]
        self.measROICounter += 1
        name = f"Square {self.measROICounter}"

        # stagger each new square so they don't all land on top of each
        # other at the image center
        n = len(self.measROIs)
        pos = [self.dimx/2 + n*(2*self.rx), self.dimy/2 + n*self.ry]

        roi = pg.RectROI(pos, [4*self.rx, self.ry], pen=color, removable=True)
        roi.measColor = color
        roi.measName = name
        roi.measWin = self._newMeasWindow()
        roi.measWin.setWindowTitle(f"MEASUREMENTS - {name}")
        winLabel = QLabel(name)
        winLabel.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 14pt;")
        winLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        roi.measWin.centralWidget().layout().insertWidget(0, winLabel)

        roi.numberLabel = pg.TextItem(text=str(self.measROICounter),
                                      color=color, anchor=(0, 1))
        roi.numberLabel.setPos(pos[0], pos[1] + self.ry)

        roi.sigRegionChanged.connect(self.measROIMoved)
        roi.sigRegionChangeFinished.connect(self.measROIChanged)
        roi.sigClicked.connect(self.measROIClicked)
        roi.sigRemoveRequested.connect(self.removeMeasROI)
        self.measROIs.append(roi)
        self.p1.addItem(roi)
        self.p1.addItem(roi.numberLabel, ignoreBounds=True)
        self.setActiveMeasROI(roi)

        self.open_widget(roi.measWin)
        self.updateMeasROI(roi)

    def setActiveMeasROI(self, roi):
        '''highlight the active square (thicker outline) among all the
        measurement squares, leave the others at their own color
        '''
        self.activeMeasROI = roi
        for r in self.measROIs:
            width = 3 if r is roi else 1
            r.setPen(pg.mkPen(r.measColor, width=width))

    def measROIClicked(self, roi, ev):
        self.setActiveMeasROI(roi)

    def measROIMoved(self, roi):
        '''keep the number label glued just above its square (top-left
        corner) while it is dragged/resized
        '''
        roi.numberLabel.setPos(roi.pos()[0], roi.pos()[1] + roi.size()[1])

    def measROIChanged(self, roi):
        '''a square has been moved/resized : make it active and push the
        updated cut to its own window right away, independently of
        ctrl+M / Measurement (which stays dedicated to the classic
        rect/circle/pentagon tool, untouched by the squares feature)
        '''
        self.setActiveMeasROI(roi)
        if roi.measWin.isWinOpen:
            self.updateMeasROI(roi)

    def removeMeasROI(self, roi):
        try:
            self.p1.removeItem(roi)
            self.p1.removeItem(roi.numberLabel)
        except Exception:
            pass
        try:
            roi.measWin.close()
        except Exception:
            pass
        if roi in self.measROIs:
            self.measROIs.remove(roi)
        if self.activeMeasROI is roi:
            self.activeMeasROI = None
            if self.measROIs:
                self.setActiveMeasROI(self.measROIs[-1])

    def updateMeasROI(self, roi):
        '''push the current frame's data for one square into its own,
        dedicated measurement window
        '''
        if self.winPref.checkBoxAxeScale.isChecked():
            scalex, scaley = self.winPref.stepX, self.winPref.stepY
        else:
            scalex, scaley = 1, 1

        cut = roi.getArrayRegion(self.data, self.imh)
        xini = roi.pos()[0]
        yini = roi.pos()[1]
        roi.measWin.setFile(self.nomFichier)
        MeasData = [cut, xini, yini, scalex, scaley]
        roi.measWin.Display(MeasData)

    def refreshMeasROIs(self):
        '''update every measurement square's own window with the data of
        the frame just received. Called on every new acquisition (see
        Display()) so each open square window stays live on its own,
        entirely independently of ctrl+M / the classic winM window.
        '''
        for roi in self.measROIs:
            if roi.measWin.isWinOpen:
                self.updateMeasROI(roi)

    def Measurement(self):
        '''how widget for measurement on all image or ROI  (max, min mean ...)
        '''
        # Échelle utilisée par winMeas pour x max/y max/x c.mass/y c.mass :
        # si "Scale Factor" est coché dans les Préférences (winPref), on
        # utilise stepX/stepY (µm/pixel réels) ; sinon pas d'échelle (1, 1,
        # positions affichées en pixels bruts).
        if self.winPref.checkBoxAxeScale.isChecked():
            scalex, scaley = self.winPref.stepX, self.winPref.stepY
        else:
            scalex, scaley = 1, 1

        if self.ite == 'rect':
            self.RectChanged()
            if self.meas is True:
                self.winM.setFile(self.nomFichier)
                self.open_widget(self.winM)
                MeasData=[self.cut,self.xini,self.yini,scalex,scaley]
                self.signalMeas.emit(MeasData)
                # self.winM.Display(self.cut)

        if self.ite == 'cercle':
            self.CercChanged()
            if self.meas is True:
                self.winM.setFile(self.nomFichier)
                self.open_widget(self.winM)
                MeasData=[self.cut,self.xini,self.yini,scalex,scaley]
                self.signalMeas.emit(MeasData)
                # self.winM.Display(self.cut)

        if self.ite == 'pentagon':
            self.PentaChanged()
            if self.meas is True:
                self.winM.setFile(self.nomFichier)
                self.open_widget(self.winM)
                MeasData=[self.cut,self.xini,self.yini,scalex,scaley]
                self.signalMeas.emit(MeasData)

        if self.ite is None:
            if self.meas is True:
                self.winM.setFile(self.nomFichier)
                self.open_widget(self.winM)
                MeasData=[self.data,0,0,scalex,scaley]
                self.signalMeas.emit(MeasData)

    def Pointing(self):
        self.open_widget(self.winPointing)
        if self.ite == 'rect':
            self.RectChanged()
            pData = self.cut
        elif self.ite == 'cercle':
            self.CercChanged()
            pData = self.cut
        elif self.ite == 'pentagon':
            self.PentaChanged()
            pData = self.cut
        else:
            pData = self.data
            self.xini = 0
            self.yini = 0

        if self.winPref.checkBoxAxeScale.isChecked() == 1:
            self.signalPointing.emit([pData, self.winPref.stepX,
                                     self.winPref.stepX,self.xini,self.yini])
            
            # self.winPointing.Display(pData,self.winPref.stepX,self.winPref.stepX)
        else:
            self.signalPointing.emit([pData,1,1,self.xini,self.yini])
            # self.winPointing.Display(pData)

    def fftTransform(self):
        # show on a new widget fft
        if self.ite == 'rect':
            self.RectChanged()
            self.open_widget(self.winFFT)
            self.winFFT.Display(self.cut)
        if self.ite == 'cercle':
            self.CercChanged()
            self.open_widget(self.winFFT)
            self.winFFT.Display(self.cut)
        if self.ite == 'line':
            self.LigneChanged()
            self.open_widget(self.winFFT1D)
            if self.cut.ndim == 1:
                datafft = np.fft.fft(np.array(self.cut))
                self.norm = abs(np.fft.fftshift(datafft))
                self.norm = np.log10(1+self.norm)
                self.winFFT1D.PLOT(self.norm)

        if self.ite is None:
            self.open_widget(self.winFFT)
            self.winFFT.Display(self.data)

    def _fitViewFullImage(self, imgWidth, imgHeight):
        """
        Ajuste la vue pour que l'image COMPLÈTE [0,imgWidth]x[0,imgHeight]
        reste toujours visible, sans jamais être recadrée.
        """
        vb = self.p1.vb
        pxW = vb.width()
        pxH = vb.height()

        if pxW <= 0 or pxH <= 0:
            # Widget pas encore dimensionné : repli simple, sera recalculé
            # correctement au premier resizeEvent
            self.p1.setLimits(xMin=0, xMax=imgWidth, yMin=0, yMax=imgHeight)
            self.p1.setRange(xRange=(0, imgWidth), yRange=(0, imgHeight), padding=0)
            return

        dataAspect = imgWidth / imgHeight
        widgetAspect = pxW / pxH

        if widgetAspect > dataAspect:
            # Widget relativement plus large que l'image : on garde Y
            # exact et on élargit X — toute la marge est ajoutée du côté
            # positif (0 reste l'origine des deux axes, plus intuitif
            # qu'un axe qui démarre en négatif)
            newWidth = imgHeight * widgetAspect
            xRange = (0, max(newWidth, imgWidth))
            yRange = (0, imgHeight)
        else:
            # Widget relativement plus haut : on garde X exact et on
            # élargit Y, toujours à partir de 0
            newHeight = imgWidth / widgetAspect
            xRange = (0, imgWidth)
            yRange = (0, max(newHeight, imgHeight))

        self.p1.setLimits(xMin=xRange[0], xMax=xRange[1], yMin=yRange[0], yMax=yRange[1])
        self.p1.setRange(xRange=xRange, yRange=yRange, padding=0)

    def resizeEvent(self, event):
        """
        Recalcule la vue si la fenêtre est redimensionnée : le ratio
        largeur/hauteur du widget change, donc la marge nécessaire pour
        garder l'image complète visible (sans la rogner) change aussi.
        """
        super().resizeEvent(event)
        imgWidth = self.imh.width()
        imgHeight = self.imh.height()
        if imgWidth and imgHeight:
            self._fitViewFullImage(imgWidth, imgHeight)

    @pyqtSlot(object)
    def Display(self, data):
        #  display the data and refresh all the calculated things and plots
        self.data = data
        
        if (self.checkBoxBg.isChecked() is True and
                self.winOpt.dataBgExist is True):
            self.labelFrameName.setText('bg sub  on frame :')
            bg = self.winOpt.dataBg
            if np.shape(bg) != np.shape(self.data):
                self._backgroundError(
                    f"Background size {np.shape(bg)} differs from image size "
                    f"{np.shape(self.data)}")
            else:
                try:
                    diff = self.data.astype(np.int32) - bg.astype(np.int32)
                    self.data = np.clip(diff, 0, None).astype(self.data.dtype)
                except Exception as e:
                    self._backgroundError(f"Background file error : {e}")

        elif (self.checkBoxBg.isChecked() is True and
                self.winOpt.dataBgExist is False):
            self._backgroundError("Background file not selected in options menu")

        if not self.checkBoxBg.isChecked():
            self.labelFrameName.setText('bgsub  off frame :')        

        # filtre
        if self.filter == 'gauss':
            self.data = gaussian_filter(self.data, self.sigma)
            # print('gauss filter')

        if self.filter == 'median':
            self.data = median_filter(self.data, size=self.sigma)
            # print('median filter')
        if self.filter == 'threshold':  # 0 si sous le seuil
            self.data = np.where(self.data < self.threshold, 0, self.data)

        if self.removeHP.isChecked() is True:
            # Remove hot pixel if data=data.max remplace by mean otherwise by data
            self.data = np.where(self.data == self.data.max(), self.data.mean(), self.data)

        # fluence
        if self.winPref.checkBoxFluence.isChecked() == 1:  # fluence on
            energy = self.winPref.energy.value()
            # print('energy',energy)
            if self.winPref.checkBoxAxeScale.isChecked() == 0:  # en pixel
                size = 1  # self.sizeFluenceX*self.sizeFluenceY
                self.labelValue = ' mJ/pixel2'
            if self.winPref.checkBoxAxeScale.isChecked() == 1:  # en micron
                size = 1E-8*self.winPref.stepX*self.winPref.stepY
                self.labelValue = ' mJ/cm2'

            enrgTot = self.roiFluence.getArrayRegion(self.data, self.imh).sum()

            self.data = 1000*(self.data*energy/enrgTot)/size  # (microJ/cm2)
        # self.p1.setAspectLocked(True,ratio=1)
        else:
            self.labelValue = ''

        # color  and sacle
        if self.checkBoxScale.isChecked() == 1:  # color autoscale on

            if self.winPref.checkBoxAxeScale.isChecked() == 1:
                self.axeY.setScale(self.winPref.stepY)
                self.axeY.setLabel('um')
            if self.winPref.checkBoxAxeScale.isChecked() == 0:
                self.scaleAxis = "off"
                self.axeY.setScale(1)
            self.imh.setImage(self.data, autoLevels=True, autoDownsample=True)
        else:
            self.imh.setImage(self.data, autoLevels=False, autoDownsample=True)
        self.updateAxeX()

        # Ajuste la vue pour que l'image COMPLÈTE reste toujours visible
        # (jamais recadrée), quel que soit le ratio largeur/hauteur du
        imgWidth = self.imh.width()
        imgHeight = self.imh.height()
        if imgWidth and imgHeight and (imgWidth, imgHeight) != getattr(self, '_lastImgSize', None):
            self._fitViewFullImage(imgWidth, imgHeight)
            self._lastImgSize = (imgWidth, imgHeight)

        # update
        self.Coupe()  # self.PlotXY() # graph update
        self.zoomRectupdate()  # update zoom rect

        if self.winHistogram.isWinOpen:
            self.winHistogram.Display(self.data)  # update live image histogram

        if self.encercled is True:
            if self.winEncercled.isWinOpen is True:
                # select the data in the corresponding ROI or the full image
                if self.ite == "rect":
                    reduced = self.plotRect.getArrayRegion(self.data, self.imh)
                elif self.ite == "cercle":
                    reduced = self.plotCercle.getArrayRegion(self.data, self.imh)
                else:
                    # self.Rectangle()
                    # reduced = self.plotRect.getArrayRegion(self.data, self.imh)
                    reduced = self.data
                self.signalEng.emit(reduced)
                
        if self.winCoupe.isWinOpen is True:
            if self.ite == 'line':
                self.LigneChanged()
                self.CUT()
            if self.ite == 'rect':
                self.RectChanged()
                self.CUT()
            if self.ite == 'cercle':
                self.CercChanged()

        if self.meas is True:
            if self.winM.isWinOpen is True:  # measurement update
                if self.ite == 'rect':
                    self.RectChanged()
                    self.Measurement()
                elif self.ite == 'cercle':
                    self.CercChanged()
                    self.Measurement()
                elif self.ite == 'pentagon':
                    self.PentaChanged()
                    self.Measurement()
                else:
                    self.Measurement()

            # each measurement square has its own window
            self.refreshMeasROIs()

        if self.fft is True:
            if self.winFFT.isWinOpen is True:  # fft update (2D, rect/cercle/pas de ROI)
                self.winFFT.Display(self.data)
            if self.winFFT1D.isWinOpen is True and self.ite == 'line':
                # fft update (1D, profil de coupe "line") : winFFT1D n'était
                self.LigneChanged()
                if self.cut.ndim == 1:
                    datafft = np.fft.fft(np.array(self.cut))
                    self.norm = abs(np.fft.fftshift(datafft))
                    self.norm = np.log10(1 + self.norm)
                    self.winFFT1D.PLOT(self.norm)

        # if self.plot3D is True:
        #     if self.Widget3D.isWinOpen==True:
        #         self.Graph3D()
        if self.winPointing.isWinOpen is True:
            self.Pointing()
        if self.winZoomMax.isWinOpen is True:
            self.ZoomMAX()
        if self.winCrop.isWinOpen is True:
            self.signalCrop.emit(self.cropImg)
        if self.spectro is True: 
            if self.winSpectro.isWinOpen is True:
                self.signalSpectro.emit(self.data)

        self.signalDisplayed.emit(True)
        
        #  autosave
        if self.checkBoxAutoSave.isChecked():  # autosave data
            
            self.pathAutoSave = str(self.conf.value(self.name+'/pathAutoSave'))
            self.fileNameSave = str(self.conf.value(self.name+'/nameFile'))
            date = time.strftime("%Y_%m_%d_%H_%M_%S")
            self.numTir = int(self.conf.value(self.name+'/tirNumber'))
            num = "%04i" % self.numTir
            if self.winOpt.checkBoxDate.isChecked():  # add the date
                nomFichier = f"{self.pathAutoSave}/{self.fileNameSave}_{num}_{date}"
            else:
                nomFichier = f"{self.pathAutoSave}/{self.fileNameSave}_{num}"

            bgSubtracted = self.checkBoxBg.isChecked() and self.winOpt.dataBgExist

            if self.winOpt.checkBoxTiff.isChecked():  # save as tiff
                self.dataS = np.rot90(self.data, 1)
                img_PIL = Image.fromarray(self.dataS)
                img_PIL.save(str(nomFichier) + '.TIFF', format='TIFF')

                if bgSubtracted and self.winOpt.checkBoxSaveOrg.isChecked():
                    # background subtracted : also save the origin (non subtracted) data
                    self.dataOrgS = np.rot90(self.dataOrg, 1)
                    img_PIL_org = Image.fromarray(self.dataOrgS)
                    img_PIL_org.save(str(nomFichier) + '_org.TIFF', format='TIFF')
            else:
                np.savetxt(str(nomFichier)+'.txt', self.data)

                if bgSubtracted and self.winOpt.checkBoxSaveOrg.isChecked():
                    # background subtracted : also save the origin (non subtracted) data
                    np.savetxt(str(nomFichier)+'_org.txt', self.dataOrg)

            if not self.winOpt.checkBoxServer.isChecked():
                # if not connected to server we had +1
                self.numTir += 1
                self.winOpt.setTirNumber(self.numTir)

            self.conf.setValue(self.name+"/tirNumber", self.numTir)
            self.fileName.setText(nomFichier)

    def mouseClick(self, evt):  # block the cross or allow to print mousse value if mousse button clicked

        if self.bloqq == 1:
            self.bloqq = 0
        else:
            self.bloqq = 1

    def mouseMoved(self, evt):
        '''
            Mouse can control the cross if avaible and
            not blocked by keyboard option (ctrl + B)
            if cross is on and not blocked the mouse move the cross and
              print the value
            If the cross is not checked and a mousse click is done ,
            mousse value is read and printed
        '''

        if self.checkBoxPlot.isChecked() is False: #  or self.bloqKeyboard is True:  # if not cross used or crossblocked by keyboard:
            
            if self.bloqq == 0:  # a left mouse click have been done mousse not  blocked
    
                pos = evt[0]  
                # using signal proxy turns original arguments into a tuple

                if self.p1.sceneBoundingRect().contains(pos):
                    mousePoint = self.vb.mapSceneToView(pos)
                    self.xMouse = (mousePoint.x())
                    self.yMouse = (mousePoint.y())

                    if ((self.xMouse > 0 and self.xMouse < self.dimx-1) and
                       (self.yMouse > 0 and self.yMouse < self.dimy - 1)):
                        
                        self.xcMouse = self.xMouse
                        self.ycMouse = self.yMouse
                        try:
                            dataCross = self.data[int(self.xcMouse),
                                                  int(self.ycMouse)]
                        except Exception:
                            # evoid to have an error if cross if out of the image
                            dataCross = 0
                            self.xcMouse = 0
                            self.ycMouse = 0

                        self.label_Cross.setText(self.crossText(self.xcMouse, self.ycMouse))

                        dataCross = round(dataCross, 3) 
                        # print(dataCross) # take data  value  on the cross
                        self.label_CrossValue.setText(f' v.= {dataCross} {self.labelValue}')

        # the cross move with the mousse mvt
        else:
            if self.bloqKeyboard is False:  # cross not  blocked by  keyboard
                if self.bloqq == 0:  # cross  not  blocked by mouse  click

                    pos = evt[0]  
                    if self.p1.sceneBoundingRect().contains(pos):

                        mousePoint = self.vb.mapSceneToView(pos)
                        self.xMouse = (mousePoint.x())
                        self.yMouse = (mousePoint.y())

                        if ((self.xMouse > 0 and self.xMouse < self.dimx-1) and
                        (self.yMouse > 0 and self.yMouse < self.dimy-1)):
                            
                            # the cross move only in the graph
                            self.xc = self.xMouse
                            self.yc = self.yMouse
                            self.vLine.setPos(self.xc)
                            self.hLine.setPos(self.yc)  
                            if self.roiCross is True:
                                self.ro1.setPos([self.xc-(self.rx/2),
                                                self.yc-(self.ry/2)])
                                
                            self.Coupe()  # on refait la coupe 

    def fwhm(self, x, y, order=3):
        """
            Determine full-with-half-maximum of
              a peaked set of points, x and y.
        """
        y = gaussian_filter(y, 5)  # filtre for reducing noise
        half_max = np.amax(y)/2.0
        s = splrep(x, y - half_max, k=order)  # F
        roots = sproot(s)  # Given the knots .
        if len(roots) > 2:
            pass

        elif len(roots) < 2:
            pass
        else:
            return np.around(abs(roots[1] - roots[0]), decimals=2)

    def Maxcross(self):
        if self.maxGraphBox.isChecked():
            # Set another cross on the maximum in green
            self.p1.addItem(self.vLineCrossMax, ignoreBounds=False)
            self.p1.addItem(self.hLineCrossMax, ignoreBounds=False)
            self.p1.addItem(self.labelCmax)
            self.labelCmax.setColor('g')
            self.labelCmax.setTextWidth(70)
            f = QFont()
            f.setPointSize(9)
            self.labelCmax.setFont(f)
            self.Coupe()
        else:
            try:
                self.p1.removeItem(self.vLineCrossMax)
                self.p1.removeItem(self.hLineCrossMax)
                self.p1.removeItem(self.labelCmax)
            except Exception:
                pass

    def Cursors(self):
        '''toggle two movable crosshair cursors ('1' cyan and '2' magenta)
        '''
        if self.cursorsBox.isChecked():
            # start centered on the image
            offset = self.dimx/10
            self.cursor1.setPos((self.dimx/2 - offset, self.dimy/2))
            self.cursor2.setPos((self.dimx/2 + offset, self.dimy/2))

            self.p1.addItem(self.cursor1, ignoreBounds=True)
            self.p1.addItem(self.cursor2, ignoreBounds=True)
            self.p1.addItem(self.labelCursor1, ignoreBounds=True)
            self.p1.addItem(self.labelCursor2, ignoreBounds=True)
            self.p1.addItem(self.labelCursors, ignoreBounds=True)
            f = QFont()
            f.setPointSize(9)
            self.labelCursor1.setFont(f)
            self.labelCursor2.setFont(f)
            self.labelCursors.setFont(f)
            self.CursorsChanged()
        else:
            try:
                self.p1.removeItem(self.cursor1)
                self.p1.removeItem(self.cursor2)
                self.p1.removeItem(self.labelCursor1)
                self.p1.removeItem(self.labelCursor2)
                self.p1.removeItem(self.labelCursors)
            except Exception:
                pass

    def CursorsChanged(self):
        '''update, for each cursor, the (x, y, value) when a cursor
        is moved
        '''
        if self.cursorsBox.isChecked():
            x1, y1 = self.cursor1.pos()
            x2, y2 = self.cursor2.pos()

            if self.winPref.checkBoxAxeScale.isChecked():  # scale axe on
                scalex, scaley = self.winPref.stepX, self.winPref.stepY
                unit = 'um'
            else:
                scalex, scaley = 1, 1
                unit = 'pix'

            values = []
            for x, y, label in ((x1, y1, self.labelCursor1),
                                (x2, y2, self.labelCursor2)):
                try:
                    v = round(float(self.data[int(x), int(y)]), 3)
                except Exception:
                    # evoid to have an error if cursor is out of the image
                    v = 0
                values.append(v)
                if self.lambdaAct.isChecked():
                    xText = f"λ= {round(self.winLambda.toLambda(x), 2)} nm"
                else:
                    xText = f"x= {round(x*scalex, 2)} {unit}"
                label.setText(f"{xText}\ny= {round(y*scaley, 2)} {unit}\nv= {v}")
                label.setPos(x, y)

            dy = (y2 - y1) * scaley
            dv = values[1] - values[0]
            if self.lambdaAct.isChecked():
                dxText = f"dλ= {round(self.winLambda.slope*(x2 - x1), 2)} nm"
            else:
                dxText = f"dx= {round((x2 - x1) * scalex, 2)} {unit}"
            self.labelCursors.setText(f"{dxText}\ndy= {round(dy, 2)} {unit}\ndv= {round(dv, 3)}")
            self.labelCursors.setPos((x1+x2)/2, (y1+y2)/2)

    def Coupe(self):
        '''make  plot profile on cross update when display new image or cross moved
        '''
        if self.maxGraphBox.isChecked():
            # Set another cross on the maximum in green
            if self.ite == 'rect':
                dataforMax = (self.plotRect.getArrayRegion(self.data, self.imh))
                x = self.plotRect.pos()[0]
                y = self.plotRect.pos()[1]
            elif self.ite == 'cercle':
                dataforMax = (self.plotCercle.getArrayRegion(self.data, self.imh))
                x = self.plotCercle.pos()[0]
                y = self.plotCercle.pos()[1]
                dataforMax = (self.plotPenta.getArrayRegion(self.data, self.imh))
                x = self.plotPentagon.pos()[0]
                y = self.plotPentagon.pos()[1]
            else:
                dataforMax = self.data
                x = 0
                y = 0
            (self.xcMax, self.ycMax) = np.unravel_index(dataforMax.argmax(), dataforMax.shape)  # take the max ndimage.measurements.center_of_mass(dataF)#
            self.xcMax = round(self.xcMax + x, 0)
            self.ycMax = round(self.ycMax + y, 0)
            self.vLineCrossMax.setPos(self.xcMax)
            self.hLineCrossMax.setPos(self.ycMax)
            self.labelCmax.setText(f"x= {self.xcMax}\ny= {self.ycMax}\nv= {round(self.data[int(self.xcMax),int(self.ycMax)], 1)}")
            self.labelCmax.setPos(int(self.xcMax), int(self.ycMax))

        if self.checkBoxPlot.isChecked() is True:

            try:
                dataCross = self.data[int(self.xc), int(self.yc)]
                coupeX = self.data[int(self.xc), :]
                coupeY = self.data[:, int(self.yc)]

            except Exception:
                # evoid to have an error if cross if out of the image
                dataCross = 0
                coupeX = np.zeros(int(self.dimy))
                coupeY = np.zeros(int(self.dimx)).T

            xxx = np.arange(0, int(self.dimx), 1)
            yyy = np.arange(0, int(self.dimy), 1)
            coupeXMax = np.max(coupeX)
            coupeYMax = np.max(coupeY)

            if coupeXMax == 0:  # avoid zero
                coupeXMax = 1
            if coupeYMax == 0:
                coupeYMax = 1

            self.label_Cross.setText(self.crossText(self.xc, self.yc))

            dataCross = round(dataCross, 3)  # take data  value  on the cross

            self.label_CrossValue.setText(f' v.= {dataCross}')

            self.curve2.setData(coupeX, yyy, clear=True)
            self.curve3.setData(xxx, coupeY, clear=True)

            # Marge garantie au-delà du pic (30%), pour que le texte FWHM ait la place
            self.pProfileLeft.setXRange(0, coupeXMax * 1.3, padding=0)
            self.pProfileBottom.setYRange(0, coupeYMax * 1.3, padding=0)

            # fwhm on the  X et Y curves if max  >20 counts if checked in winOpt

            if self.winPref.checkBoxFwhm.isChecked():  # show fwhm values on graph
                if coupeXMax > 20:
                    try:
                        fwhmX = self.fwhm(yyy, coupeX, order=3)
                    except Exception:
                        fwhmX = None
                    if fwhmX is None:
                        self.textX.setText('')
                    else:
                        if self.winPref.checkBoxAxeScale.isChecked():
                            self.textX.setText(f'fwhm = {round(fwhmX*self.winPref.stepX, 2)}um', color='w')
                        else:
                            self.textX.setText(f'fwhm = {round(fwhmX, 2)}', color='w')
                    yCXmax = yyy[np.argmax(coupeX)]
                    self.textX.setPos(coupeXMax * 1.15, yCXmax)

                if coupeYMax > 20:
                    try:
                        fwhmY = self.fwhm(xxx, coupeY, order=3)
                    except Exception:
                        fwhmY = None
                    xCYmax = xxx[np.argmax(coupeY)]
                    if fwhmY is None:
                        self.textY.setText('', color='w')
                    else:
                        if self.lambdaAct.isChecked():
                            self.textY.setText(f'fwhm = {round(fwhmY*abs(self.winLambda.slope), 2)}nm', color='w')
                        elif self.winPref.checkBoxAxeScale.isChecked() == 1:
                            self.textY.setText(f'fwhm = {round(fwhmY*self.winPref.stepY, 2)}um', color='w')
                        else:
                            self.textY.setText(f'fwhm = {round(fwhmY, 2)}', color='w')
                    self.textY.setPos(xCYmax, coupeYMax * 1.15)

        else:  # write mouse value and not cross value
            
            try:
                dataCross = self.data[int(self.xcMouse), int(self.ycMouse)]

            except Exception:
                dataCross = 0  # evoid to have an error if mousse is out of the image
                self.xc = 0
                self.yc = 0

            self.label_Cross.setText(self.crossText(self.xcMouse, self.ycMouse))

            dataCross = round(dataCross, 3)  # take data  value  on the mousse
            self.label_CrossValue.setText(f' v.= {dataCross} {self.labelValue}')

        # refresh the cursors delta readout too (unit switches px/um if the
        # "Scale Factor" preference is toggled while the cursors are shown,
        self.CursorsChanged()

    def PlotXY(self):
        '''plot curves on the  graph
        '''
        # Les graphes de coupe doivent être visibles seulement si la croix
        # est active ET que l'option "Cross Section" est cochée
        showProfiles = (self.checkBoxPlot.isChecked() == 1 and self.winPref.labelCrossOpt.isChecked() == True)

        if showProfiles:
            # Remet les graphes de coupe dans la grille
            if self.pProfileLeft not in self.winImage.ci.items:
                self.winImage.addItem(self.pProfileLeft, row=0, col=0)
                self.winImage.addItem(self.pProfileBottom, row=1, col=1)
                self.winImage.ci.layout.setColumnStretchFactor(0, 1)
                self.winImage.ci.layout.setColumnStretchFactor(1, 4)
                self.winImage.ci.layout.setRowStretchFactor(0, 4)
                self.winImage.ci.layout.setRowStretchFactor(1, 1)
            self.pProfileLeft.show()
            self.pProfileBottom.show()
        else:
            # Retire complètement les graphes de coupe de la grille 
            if self.pProfileLeft in self.winImage.ci.items:
                self.winImage.removeItem(self.pProfileLeft)
                self.winImage.removeItem(self.pProfileBottom)
                self.winImage.ci.layout.setColumnStretchFactor(0, 0)
                self.winImage.ci.layout.setColumnStretchFactor(1, 1)
                self.winImage.ci.layout.setRowStretchFactor(0, 1)
                self.winImage.ci.layout.setRowStretchFactor(1, 0)

        if self.checkBoxPlot.isChecked() == 1:
            self.p1.addItem(self.vLine, ignoreBounds=False)
            self.p1.addItem(self.hLine, ignoreBounds=False)
            self.p1.showAxis('left', show=True)
            self.p1.showAxis('bottom', show=True)
            if self.roiCross is True:
                self.p1.addItem(self.ro1)
            self.Coupe()
        else:
            self.p1.removeItem(self.vLine)
            self.p1.removeItem(self.hLine)
            self.p1.showAxis('left', show=False)
            # wavelength axis stay visible without the cross
            self.p1.showAxis('bottom', show=self.lambdaAct.isChecked())
            if self.roiCross is True:
                self.p1.removeItem(self.ro1)

    def paletteup(self):
        # change the color scale
        levels = self.imh.getLevels()
        if levels[0] is None:
            xmax = self.data.max()
            xmin = self.data.min()
        else:
            xmax = levels[1]
            xmin = levels[0]

        self.imh.setLevels([xmin, xmax-(xmax - xmin) / 10])
        self.hist.setLevels(xmin, xmax-(xmax - xmin) / 10)
        self.hist.setHistogramRange(xmin, xmax-(xmax - xmin) / 10)

    def palettedown(self):

        levels = self.imh.getLevels()
        if levels[0] is None:
            xmax = self.data.max()
            xmin = self.data.min()
        else:
            xmax = levels[1]
            xmin = levels[0]

        self.imh.setLevels([xmin, xmax + (xmax - xmin) / 10])
        self.hist.setLevels(xmin, xmax+(xmax - xmin) / 10)
        self.hist.setHistogramRange(xmin, xmax + (xmax - xmin) / 10)

    def paletteauto(self):

        xmax = self.data.max()
        xmin = self.data.min()
        if xmax == xmin:
            xmax = xmin+1

        self.imh.setLevels([xmin, xmax])
        self.hist.setHistogramRange(xmin, xmax)

    def contrast(self):
        if self.ite == 'rect':
            self.cont = (self.plotRect.getArrayRegion(self.data, self.imh))
            xmax = self.cont.max()
            xmin = self.cont.min()
        else:
            xmax = self.data.max()
            xmin = self.data.min()
        xmin = 0.05*xmax
        xmax = 0.95*xmax
        self.imh.setLevels([xmin, xmax])
        self.hist.setHistogramRange(xmin, xmax)

    def Setcolor(self):
        # set the colorbar color
        action = self.sender()
        self.colorBar = str(action.text())
        self.hist.gradient.loadPreset(self.colorBar)
    
    def ColorBarSet(self):
        
        levels = self.imh.getLevels()
        if levels[0] is None:
            xmax = self.data.max()
            xmin = self.data.min()
        else:
            xmax = round(levels[1],2)
            xmin = round(levels[0],2)
        self.colorBarWidgetValue.set_values(xmin,xmax)
        
        self.open_widget(self.colorBarWidgetValue)
        self.checkBoxScale.setChecked(False)
     
    def Color(self):
        '''image in colour/n&b
        '''
        if self.checkBoxColor.isChecked():
            self.checkBoxColor.setIcon(QtGui.QIcon(self.icon + "colors-icon.png"))
            self.hist.gradient.loadPreset(self.colorBar)
            self.checkBoxColor.setText('Color On')
        else:
            self.hist.gradient.loadPreset('grey')
            self.checkBoxColor.setIcon(QtGui.QIcon(self.icon + "circleGray.png"))
            self.checkBoxColor.setText('Grey')
            
    def _backgroundError(self, text):
        '''Turn background subtraction off and warn once, without blocking.
        Called from Display(), i.e. possibly on every frame while the camera
        runs : a modal dialog there would block the GUI (no Stop possible)
        and pile up a new dialog on each image.'''
        self.checkBoxBg.setChecked(False)
        self.BackgroundF()
        msg = getattr(self, '_bgErrorMsg', None)
        if msg is not None and msg.isVisible():
            msg.setInformativeText(text)
            return
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setText("Background not subtracted !")
        msg.setInformativeText(text)
        msg.setWindowTitle("Warning ...")
        msg.setWindowModality(QtCore.Qt.WindowModality.NonModal)
        self._bgErrorMsg = msg
        msg.show()

    def BackgroundF(self):
        if self.checkBoxBg.isChecked() and not self.winOpt.dataBgExist:
            # ticked without a background loaded : warn now, not on each frame
            self._backgroundError("Background file not selected in options menu")
            return
        if self.checkBoxBg.isChecked():
            self.checkBoxBg.setIcon(QtGui.QIcon(self.icon + "userM.png"))
            self.checkBoxBg.setText('Background soustraction On')
        else:
            self.checkBoxBg.setIcon(QtGui.QIcon(self.icon+"user.png"))
            self.checkBoxBg.setText('Background soustraction Off')

    def updateServer(self):
        if IS_LHC:
            if self.winSpectro:
                data = {
                    "state": "running", 
                    "data":self.winSpectro.data_dict,
                    "name":"spectrum"
                }
                self.serv.set_data(data)

    def StreamingIcon(self):
        if self.checkBoxStream.isChecked():
            self.checkBoxStream.setIcon(QtGui.QIcon(self.icon+"antennaOn.png"))
            self.checkBoxStream.setText('Streaming On')
            print("On")
        else :
            self.checkBoxStream.setIcon(QtGui.QIcon(self.icon+"antennaOff.png"))
            self.checkBoxStream.setText('Streaming Off')
            print("Off")

    def Streaming(self):
        pass

    def setRoiCross(self, checked):
        '''show / hide the circle on the cross (Preferences window)'''
        self.roiCross = bool(checked)
        if self.roiCross:
            self.ro1.setPos([self.xc-(self.rx/2), self.yc-(self.ry/2)])
            if self.checkBoxPlot.isChecked() and self.ro1 not in self.p1.items:
                self.p1.addItem(self.ro1)
        elif self.ro1 in self.p1.items:
            self.p1.removeItem(self.ro1)

    def roiChanged(self):

        self.rx = self.ro1.size()[0]
        self.ry = self.ro1.size()[1]
        self.conf.setValue(self.name+"/rx", int(self.rx))
        self.conf.setValue(self.name+"/ry", int(self.ry))

    def bloquer(self):  # block the cross by keyboard

        self.bloqKeyboard = bool(True)
        self.conf.setValue(self.name+"/xc", int(self.xc))  # save cross postion in ini file
        self.conf.setValue(self.name+"/yc", int(self.yc))
        self.conf.setValue(self.name+"/bloqKeyboard", bool(self.bloqKeyboard))
        self.vLine.setPen('r')
        self.hLine.setPen('r')
        self.ro1.setPen('r')

    def debloquer(self):  # unblock the cross
        self.bloqKeyboard = bool(False)
        self.vLine.setPen('y')
        self.hLine.setPen('y')
        self.ro1.setPen('y')
        self.conf.setValue(self.name+"/bloqKeyboard", bool(self.bloqKeyboard))

    def HIST(self):
        '''show histogramm s
        '''
        if not self.checkBoxHist.isChecked():
            self.winImage.removeItem(self.hist)
        else:
            self.winImage.addItem(self.hist)

    def ShowHistogramImage(self):
        ''' open/close the live histogram (pixel intensity distribution) window
        toggled from the Image menu, updates live each time a new image is displayed
        '''
        if self.histoImageAction.isChecked():
            self.open_widget(self.winHistogram)
            self.winHistogram.Display(self.data)
        else:
            if self.winHistogram.isWinOpen:
                self.winHistogram.hide()

    def Gauss(self):
        '''gauss filter
        '''
        self.filter = 'gauss'
        sigma, ok = QInputDialog.getInt(self, 'Gaussian Filter ', 'Enter sigma value (radius)')
        if ok:
            self.sigma = sigma
            self.menuFilter.setTitle('F: Gaussian')
            self.Display(self.data)

    def Median(self):
        '''median  filter
        '''
        self.filter = 'median'
        sigma, ok = QInputDialog.getInt(self, 'Median Filter ', 'Enter sigma value (radius)')
        if ok:
            self.sigma = sigma
            self.menuFilter.setTitle('F: Median')
            self.Display(self.data)

    def Threshold(self):
        self.filter = 'threshold'
        threshold, ok = QInputDialog.getInt(self, 'Threshold Filter ', 'Enter threshold value')
        if ok:
            self.threshold = threshold
            self.menuFilter.setTitle('F: Threshold')
            self.Display(self.data)

    def Orig(self):
        """
        return data without filter
        """
        self.data = self.dataOrg
        self.filter = 'origin'
        self.Display(self.data)
        self.menuFilter.setTitle('Filters')
        # print('original data')

    def OpenF(self, fileOpen=False):
        # open file in txt spe TIFF sif jpeg png  format
        fileOpen = fileOpen

        if fileOpen is False:

            chemin = self.conf.value(self.name+"/path")
            fname = QFileDialog.getOpenFileNames(self, "Open File", chemin, "Images (*.txt *.spe *.TIFF *.tiff *.tif *.TIF *.sif);;Text File(*.txt);;Ropper File (*.SPE);;Andor File(*.sif);; TIFF file(*.TIFF *.tiff *.tif *.TIF)")
            self.openedFiles = fname[0]

            self.nbOpenedImage = len(self.openedFiles)
            if self.nbOpenedImage == 0:  # dialog cancelled
                return getattr(self, 'data', None)

            if self.nbOpenedImage == 1:
                fichier = self.openedFiles[0]
                self.sliderImage.setEnabled(False)

            if self.nbOpenedImage > 1:
                fichier = self.openedFiles[0]
                self.sliderImage.setMinimum(0)
                self.sliderImage.setMaximum(self.nbOpenedImage - 1)
                self.sliderImage.setValue(0)
                self.sliderImage.setEnabled(True)
        else:
            fichier = str(fileOpen)

        ext = os.path.splitext(fichier)[1]

        if ext == '.txt':  # text file
            data = np.loadtxt(str(fichier))
        elif ext == '.spe' or ext == '.SPE':  # SPE file
            dataSPE = SpeFile(fichier)
            data1 = dataSPE.data[0]  # .transpose() # first frame
            data = data1  # np.flipud(data1)
        elif ext.lower() in ('.tif', '.tiff', '.jpg', '.jpeg', '.png'):  # tiff File
            dat = Image.open(fichier)
            data = np.array(dat)
            data = np.rot90(data, 3)
        elif ext == '.sif':
            sifop = SifFile()
            im = sifop.openA(fichier)
            data = np.rot90(im, 3)
#            self.data = self.data[250:495,:]
        else:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setText("Wrong file format !")
            msg.setInformativeText("The format of the file must be : .SPE  .TIFF .sif  png jpeg or .txt ")
            msg.setWindowTitle("Warning ...")
            msg.setWindowFlags(QtCore.Qt.WindowType.WindowStaysOnTopHint)
            msg.exec()
            return getattr(self, 'data', None)

        chemin = os.path.dirname(fichier)
        self.conf.setValue(self.name+"/path", chemin)
        self.conf.setValue(self.name+"/lastFichier", os.path.split(fichier)[1])
        print('Open file  :  ', fichier)

        self.fileName.setText(str(fichier))
        self.nomFichier = os.path.split(fichier)[1]

        self.winHistory.Display(fichier)

        self.data = data
        self.dimy = np.shape(self.data)[1]
        self.dimx = np.shape(self.data)[0]
        self.dataOrgScale = self.data
        self.dataOrg = self.data
        self.Display(self.data)
        return self.data
    
    def StactF(self):

        chemin = self.conf.value(self.name+"/path")
        fname = QFileDialog.getOpenFileNames(self, "Open Multi files", chemin, "Images (*.txt *.spe *.TIFF *.tiff *.tif *.TIF *.sif);;Text File(*.txt);;Ropper File (*.SPE);;Andor File(*.sif);; TIFF file(*.TIFF *.tiff *.tif *.TIF)")
        self.openedFiles = fname[0]
        self.nbOpenedImage = len(self.openedFiles)
        
        datS = []
        
        for i in range (0,self.nbOpenedImage):
            fichier = self.openedFiles[i]
            ext = os.path.splitext(fichier)[1]
            if ext == '.txt':  # text file
                data = np.loadtxt(str(fichier))
            elif ext == '.spe' or ext == '.SPE':  # SPE file
                dataSPE = SpeFile(fichier)
                data1 = dataSPE.data[0]  # .transpose() # first frame
                data = data1  # np.flipud(data1)
            elif ext.lower() in ('.tif', '.tiff', '.jpg', '.jpeg', '.png'):  # tiff File
                dat = Image.open(fichier)
                data = np.array(dat)
                data = np.rot90(data, 3)
            elif ext == '.sif':
                sifop = SifFile()
                im = sifop.openA(fichier)
                data = np.rot90(im, 3)
    #            self.data = self.data[250:495,:]
            else:
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Icon.Critical)
                msg.setText("Wrong file format !")
                msg.setInformativeText("The format of the file must be : .SPE  .TIFF .sif  png jpeg or .txt ")
                msg.setWindowTitle("Warning ...")
                msg.setWindowFlags(QtCore.Qt.WindowType.WindowStaysOnTopHint)
                msg.exec()
                continue
        
            datS.append(data)

        if not datS:  # dialog cancelled or no readable file
            return
        datS = np.array(datS) 
        chemin = os.path.dirname(fichier)
        self.conf.setValue(self.name+"/path", chemin)
        self.conf.setValue(self.name+"/lastFichier", os.path.split(fichier)[1])
        self.data = datS.sum(axis=0)
        self.dimy = np.shape(self.data)[1]
        self.dimx = np.shape(self.data)[0]
        self.dataOrgScale = self.data
        self.dataOrg = self.data
        self.Display(self.data)


    def OpenFNewWin(self):

        chemin = self.conf.value(self.name+"/path")
        fname = QFileDialog.getOpenFileNames(self, "Open File", chemin, "Images (*.txt *.spe *.TIFF *.tiff *.tif *.TIF *.sif);;Text File(*.txt);;Ropper File (*.SPE);;Andor File(*.sif);; TIFF file(*.TIFF *.tiff *.tif *.TIF)")
        self.openedFiles = fname[0]
        if not self.openedFiles:  # dialog cancelled
            return
        fichier = self.openedFiles[0]
        ext = os.path.splitext(fichier)[1]

        if ext == '.txt':  # text file
            data = np.loadtxt(str(fichier))
        elif ext == '.spe' or ext == '.SPE':  # SPE file
            dataSPE = SpeFile(fichier)
            data1 = dataSPE.data[0]  # .transpose() # first frame
            data = data1  # np.flipud(data1)
        elif ext.lower() in ('.tif', '.tiff', '.jpg', '.jpeg', '.png'):  # tiff File
            dat = Image.open(fichier)
            data = np.array(dat)
            data = np.rot90(data, 3)
        elif ext == '.sif':
            sifop = SifFile()
            im = sifop.openA(fichier)
            data = np.rot90(im, 3)
#            self.data = self.data[250:495,:]
        else:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setText("Wrong file format !")
            msg.setInformativeText("The format of the file must be : .SPE  .TIFF .sif  png jpeg or .txt ")
            msg.setWindowTitle("Warning ...")
            msg.setWindowFlags(QtCore.Qt.WindowType.WindowStaysOnTopHint)
            msg.exec()
            return

        chemin = os.path.dirname(fichier)
        self.conf.setValue(self.name+"/path", chemin)
        self.conf.setValue(self.name+"/lastFichier", os.path.split(fichier)[1])
        print('Open file  :  ', fichier)

        self.newWindow = SEELIGHT(conf=self.conf, name=self.name)
        self.open_widget(self.newWindow)
        self.newWindow.setWindowTitle(fichier)
        self.newWindow.data = data
        self.newWindow.dimy = np.shape(data)[1]
        self.newWindow.dimx = np.shape(data)[0]
        self.newWindow.dataOrgScale = data
        self.newWindow.dataOrg = data
        self.newWindow.Display(data)

    def SliderImgFct(self):  # open multiimage
        nbImgToOpen = int(self.sliderImage.value())
        self.OpenF(fileOpen=self.openedFiles[nbImgToOpen])

    def SaveF(self):
        # save data  in TIFF or Text  files
        if self.winOpt.checkBoxTiff.isChecked() is True:
            fname = QFileDialog.getSaveFileName(self, "Save data as TIFF", self.path)
            self.path = os.path.dirname(str(fname[0]))
            fichier = fname[0]

            ext = os.path.splitext(fichier)[1]
            # print(ext)
            print(fichier, ' is saved')
            self.conf.setValue(self.name+"/path", self.path)
            time.sleep(0.1)
            self.dataS = np.rot90(self.data, 1)
            img_PIL = Image.fromarray(self.dataS)

            img_PIL.save(str(fname[0]) + '.TIFF', format='TIFF')
            self.fileName.setText(fname[0]+'.TIFF')

            bgSubtracted = self.checkBoxBg.isChecked() and self.winOpt.dataBgExist
            if bgSubtracted and self.winOpt.checkBoxSaveOrg.isChecked():
                # background subtracted : also save the origin (non subtracted) data
                self.dataOrgS = np.rot90(self.dataOrg, 1)
                img_PIL_org = Image.fromarray(self.dataOrgS)
                img_PIL_org.save(str(fname[0]) + '_org.TIFF', format='TIFF')

        else:
            fname = QFileDialog.getSaveFileName(self, "Save data as txt", self.path)
            self.path = os.path.dirname(str(fname[0]))
            fichier = fname[0]
            self.dataS = np.rot90(self.data, 1)
            ext = os.path.splitext(fichier)[1]
            print(fichier, ' is saved')
            self.conf.setValue(self.name+"/path", self.path)
            time.sleep(0.1)
            np.savetxt(str(fichier)+'.txt', self.dataS)
            self.fileName.setText(fname[0]+str(ext))

            bgSubtracted = self.checkBoxBg.isChecked() and self.winOpt.dataBgExist
            if bgSubtracted and self.winOpt.checkBoxSaveOrg.isChecked():
                # background subtracted : also save the origin (non subtracted) data
                self.dataOrgS = np.rot90(self.dataOrg, 1)
                np.savetxt(str(fichier)+'_org.txt', self.dataOrgS)

    def checkUpdate(self):
        '''
        Compare the installed version to the one on GitHub (master branch)
        and, if different, offer to update with :
        pip install --upgrade git+https://github.com/julienGautier77/visu.git

        On Linux visu is generally installed in a venv (loaenv) so pip works
        without admin rights. On Windows it is often installed directly in
        python's site-packages, so the update requires an administrator cmd.
        '''
        urlVersion = 'https://raw.githubusercontent.com/julienGautier77/visu/master/visu/__init__.py'
        try:
            with urllib.request.urlopen(urlVersion, timeout=5) as response:
                content = response.read().decode('utf-8')
            remoteVersion = re.search(r"__version__\s*=\s*['\"]([^'\"]+)['\"]", content).group(1)
        except Exception as e:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setText("Unable to check for update")
            msg.setInformativeText(str(e))
            msg.setWindowTitle("Update")
            msg.exec()
            return

        if remoteVersion == self.version:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setText(f"Visu is up to date (version {self.version})")
            msg.setWindowTitle("Update")
            msg.exec()
            return

        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setText(f"A new version is available : {remoteVersion} (installed : {self.version})")
        msg.setInformativeText("Update now ?")
        msg.setWindowTitle("Update")
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        reply = msg.exec()
        if reply != QMessageBox.StandardButton.Yes:
            return

        pipCmd = [sys.executable, '-m', 'pip', 'install', '--upgrade',
                  'git+https://github.com/julienGautier77/visu.git']
        try:
            result = subprocess.run(pipCmd, capture_output=True, text=True, timeout=300)
        except Exception as e:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setText("Update failed")
            msg.setInformativeText(str(e))
            msg.setWindowTitle("Update")
            msg.exec()
            return

        msg = QMessageBox()
        if result.returncode == 0:
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setText(f"Visu has been updated to version {remoteVersion}.")
            msg.setInformativeText("Restart the application to use the new version.")
        else:
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setText("Update failed.")
            msg.setInformativeText(
                "On Windows, visu is often installed directly in python's site-packages : "
                "open a command prompt as administrator and run :\n\n"
                + ' '.join(pipCmd) + "\n\nError :\n" + result.stderr[-1500:])
        msg.setWindowTitle("Update")
        msg.exec()

    @pyqtSlot(object)
    def newDataReceived(self, data):
        '''
            Do display and save origin data when new Displadata signal is  sent to  visu
        '''
        self.data = data
        self.ImgFrame.animateClick()  # change icon data when receive image
        if self.flipButton.isChecked() == 1 and self.flipButtonVert.isChecked() == 1:
            self.data = np.flipud(self.data)
            self.data = np.fliplr(self.data)
        elif self.flipButton.isChecked() == 1:
            self.data = np.flipud(self.data)
        elif self.flipButtonVert.isChecked() == 1:
            self.data = np.fliplr(self.data)
        else:
            self.data = data

        self.data = np.rot90(self.data, self.winPref.rotateValue)
        self.dimy = np.shape(self.data)[1]
        self.dimx = np.shape(self.data)[0]
        self.dataOrgScale = self.data
        self.dataOrg = self.data

        self.Display(self.data)
        self.updateServer()
        self.frameName.setText(f'{self.frameNumber}')
        self.frameNumber = self.frameNumber + 1

    def ScaleImg(self):
        # scale Axis px to um
        if self.winPref.checkBoxAxeScale.isChecked():
            self.scaleAxis = "on"
            self.LigneChanged()
        else:
            self.scaleAxis = "off"
        self.data = self.dataOrg
        if self.winPref.checkBoxFluence.isChecked():
            # fluence on
            self.p1.addItem(self.roiFluence)
            self.fluenceFct()
        else:
            try:
                self.p1.removeItem(self.roiFluence)
            except Exception:
                pass
        self.Display(self.data)

    def lambdaChanged(self):
        # lambda option toggled or calibration changed
        self.p1.showAxis('bottom', show=(self.lambdaAct.isChecked() or self.checkBoxPlot.isChecked()))
        if self.ite == 'line':
            self.LigneChanged()
        self.Display(self.dataOrg)

    def updateAxeX(self):
        # X axis in nm (lambda) or um (scale factor) or pixel
        if self.lambdaAct.isChecked():
            self.axeX.setScale(self.winLambda.slope)
            self.axeX.setOffset(self.winLambda.offset)
            self.axeX.setLabel('λ (nm)')
            self.axeX.showLabel(True)
        elif self.winPref.checkBoxAxeScale.isChecked():
            self.axeX.setOffset(0)
            self.axeX.setScale(self.winPref.stepX)
            self.axeX.setLabel('um')
            self.axeX.showLabel(True)
        else:
            self.axeX.setOffset(0)
            self.axeX.setScale(1)
            self.axeX.showLabel(False)

    def crossText(self, x, y):
        # text of the position (cross or mouse) in the status bar
        if self.winPref.checkBoxAxeScale.isChecked():
            yText = f'y = {round(int(y)*self.winPref.stepY, 2)}um'
        else:
            yText = f'y = {int(y)}'
        if self.lambdaAct.isChecked():
            xText = f'λ = {round(self.winLambda.toLambda(int(x)), 2)}nm'
        elif self.winPref.checkBoxAxeScale.isChecked():
            xText = f'x = {round(int(x)*self.winPref.stepX, 2)}um'
        else:
            xText = f'x = {int(x)}'
        return f'{xText}  {yText}'

    def zoomRectAct(self):  # zoom fonction Display data on a range difined by a rectangular  roi
        
        if self.plotRectZoomEtat == "Zoom":
            self.p1.addItem(self.plotRectZoom)
            self.plotRectZoom.setSize(size=(2*self.rx,2*self.ry), center=None)
            self.plotRectZoom.setPos([self.xc-1*self.rx, self.yc-1*self.ry])
            self.ZoomRectButton.setIcon(QtGui.QIcon(self.icon+"zoom-in.png"))
            self.plotRectZoomEtat = "ZoomIn"
            self.ZoomRectButton.setText('Zoom In')

        elif self.plotRectZoomEtat == "ZoomIn":
            self.ZoomRectButton.setIcon(QtGui.QIcon(self.icon+"zoom-out.png"))
            self.xZoomMin = (self.plotRectZoom.pos()[0])
            self.yZoomMin = (self.plotRectZoom.pos()[1])
            self.xZoomMax = (self.plotRectZoom.pos()[0]) + self.plotRectZoom.size()[0]
            self.yZoomMax = (self.plotRectZoom.pos()[1]) + self.plotRectZoom.size()[1]
            self.p1.setXRange(self.xZoomMin, self.xZoomMax)

            self.p1.setYRange(self.yZoomMin, self.yZoomMax)
            self.p1.setAspectLocked(False)
            self.p1.removeItem(self.plotRectZoom)
            self.ZoomRectButton.setText('Zoom Out')
            self.plotRectZoomEtat = "ZoomOut"

        elif self.plotRectZoomEtat == "ZoomOut":
            self.p1.setYRange(0, self.dimy, update=True)
            self.p1.setXRange(0, self.dimx, update=True)
            # self.p1.setLimits(minXRange=0,maxXRange=self.dimx,minYRange=0,maxYRange=self.dimy,xMin=0,yMin=0,xMax=self.dimx,yMax=self.dimy)
            self.ZoomRectButton.setIcon(QtGui.QIcon(self.icon+"loupe.png"))
            self.ZoomRectButton.setText('Zoom rect')
            self.plotRectZoomEtat = "Zoom"
            self.p1.setAspectLocked(True)
            # print(self.p1.viewRange(),self.p1.viewRect())
            self.p1.autoRange()
        self.Coupe()  # update profile line

    def zoomRectupdate(self):

        if self.plotRectZoomEtat == "ZoomOut":
            self.p1.setXRange(self.xZoomMin, self.xZoomMax)
            self.p1.setYRange(self.yZoomMin, self.yZoomMax)
            self.p1.setAspectLocked(True)

    def flipAct(self):
        # flip the image up/down
        self.data = np.flipud(self.data)
        self.Display(self.data)

    def flipVertAct(self):
        # flip the image left/right
        self.data = np.fliplr(self.data)
        self.Display(self.data)

    def open_widget(self, fene):
        """ open new widget
        """
        
        if fene.isWinOpen is False:
            fene.setup
            fene.isWinOpen = True

            # fene.Display(self.data)
            fene.show()
        else:
            # fene.activateWindow()
            # fene.raise_()
            fene.showNormal()

    def dragEnterEvent(self, e):
        e.accept()

    def dropEvent(self, e):
        # allow to drop image in visu and open it
        listFile = []
        for url in e.mimeData().urls():
            listFile .append(str(url.toLocalFile()))
        e.accept()

        if len(listFile) > 1:  # open multi file in drag process
            self.openedFiles = listFile
            self.sliderImage.setMinimum(0)
            self.sliderImage.setMaximum(len(listFile) - 1)
            self.sliderImage.setValue(0)
            self.sliderImage.setEnabled(True)

        self.OpenF(fileOpen=listFile[0])

    def checkBoxScaleImage(self):

        if self.checkBoxScale.isChecked():
            self.checkBoxScale.setIcon(QtGui.QIcon(self.icon+"expand.png"))
            self.checkBoxScale.setText('Auto Scale On')
        else:
            self.checkBoxScale.setIcon(QtGui.QIcon(self.icon+"minimize.png"))
            self.checkBoxScale.setText('Auto Scale Off')

    def setToolButtonHighlight(self, action, checked):
        ''' soft, semi-transparent green highlight on a toolbar button
        when its checkable action is on (used for autoscale and autosave)
        '''
        btn = self.toolBar.widgetForAction(action)
        if btn is not None:
            if checked:
                btn.setStyleSheet(
                    "QToolButton { background-color: rgba(0, 255, 0, 80); border-radius: 4px; }")
            else:
                btn.setStyleSheet("")

    def autoSaveColor(self):

        if self.checkBoxAutoSave.isChecked():
            self.checkBoxAutoSave.setIcon(QtGui.QIcon(self.icon+"saveAutoOn.png"))
            self.checkBoxAutoSave.setText('Auto Save on')
        else:
            self.checkBoxAutoSave.setIcon(QtGui.QIcon(self.icon + "diskette.png"))
            self.checkBoxAutoSave.setText('Auto Save off')

    def fluenceFct(self):
        self.sizeFluenceX = self.roiFluence.size()[0]
        self.sizeFluenceY = self.roiFluence.size()[1]
        self.Display(self.data)

    def ZoomMAX(self):
        self.open_widget(self.winZoomMax)
        self.winZoomMax.SetTITLE('MAX')
        self.maxx = round(self.data.max(), 3)
        self.winZoomMax.setZoom(self.maxx)

    def Crop(self):
        self.open_widget(self.winCrop)
        self.CropChanged()

    def CropChanged(self):
        if self.winCrop.isWinOpen is True:

            if self.ite == "pentagon":
                self.cropImg = self.plotPentagon.getArrayRegion(self.data, self.imh)
            elif self.ite == 'rect':
                self.cropImg = self.plotRect.getArrayRegion(self.data, self.imh)
            elif self.ite == 'cercle':
                self.cropImg = self.plotCercle.getArrayRegion(self.data, self.imh)
            else:
                self.cropImg = self.data
            self.winCrop.Display(self.cropImg)

    def spectroFunct(self):
        self.open_widget(self.winSpectro)
        self.signalSpectro.emit(self.data)

    def closeEvent(self, event):
        self.close()
        time.sleep(0.1)
        event.accept

    def close(self):

        # when the window is closed
        if self.encercled is True:
            if self.winEncercled.isWinOpen is True:
                self.winEncercled.close()
        if self.winCoupe.isWinOpen is True:
            self.winCoupe.close()
        if self.meas is True:
            if self.winM.isWinOpen is True:
                self.winM.close()
        if self.winOpt.isWinOpen is True:
            self.winOpt.close()
        if self.winPref.isWinOpen is True:
            self.winPref.close()
        if self.winLambda.isWinOpen is True:
            self.winLambda.close()
        if self.fft is True:
            if self.winFFT.isWinOpen is True:
                self.winFFT.close()
            if self.winFFT1D.isWinOpen is True:
                self.winFFT1D.close()
        if self.winCrop.isWinOpen is True:
            self.winCrop.close()
        if self.winHistogram.isWinOpen is True:
            self.winHistogram.close()
        if self.spectro is True:
            if self.winSpectro.isWinOpen is True:
                self.winSpectro.close()
        
        if IS_LHC:
            self.serv.stop()


class WINHISTOGRAM(QWidget):
    ''' Standalone window showing the live histogram (pixel intensity
    distribution) of the image currently displayed in SEE.
    Opened/closed from the Image menu ('Show Image Histogram') and
    refreshed automatically each time SEE.Display() is called, as long
    as the window is open.
    '''

    def __init__(self, parent=None):
        super().__init__()
        self.parentSEE = parent
        self.isWinOpen = False
        self.nbins = 256
        self.histLocked = False
        self.histEdges = None
        self.histCounts = None
        self.setWindowTitle('Image Histogram')
        if parent is not None:
            try:
                self.setWindowIcon(QIcon(parent.icon + 'LOA.png'))
            except Exception:
                pass
        self.setup()

    def setup(self):
        self.histPlot = pg.PlotWidget()
        self.histPlot.setLabel('bottom', 'pixel value')
        self.histPlot.setLabel('left', 'counts')
        self.histPlot.showGrid(x=True, y=True, alpha=0.3)
        try:
            self.curve = self.histPlot.plot([0, 1], [0], stepMode="center",
                                            fillLevel=0,
                                            brush=(0, 170, 255, 120),
                                            pen=pg.mkPen('c', width=1))
        except TypeError:
            # older pyqtgraph versions use a boolean stepMode
            self.curve = self.histPlot.plot([0, 1], [0], stepMode=True,
                                            fillLevel=0,
                                            brush=(0, 170, 255, 120),
                                            pen=pg.mkPen('c', width=1))
        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.histPlot)

        # crosshair + readout of the value under the mouse
        self.vLineHist = pg.InfiniteLine(angle=90, movable=False, pen='y')
        self.hLineHist = pg.InfiniteLine(angle=0, movable=False, pen='y')
        self.histPlot.addItem(self.vLineHist, ignoreBounds=True)
        self.histPlot.addItem(self.hLineHist, ignoreBounds=True)
        self.vLineHist.hide()
        self.hLineHist.hide()

        self.label_HistMouse = QLabel('value =        counts = ')
        layout.addWidget(self.label_HistMouse)

        self.setLayout(layout)
        self.resize(500, 380)

        self.proxyHist = pg.SignalProxy(self.histPlot.scene().sigMouseMoved,
                                        rateLimit=60, slot=self.mouseMovedHist)
        self.histPlot.scene().sigMouseClicked.connect(self.mouseClickHist)

    def mouseClickHist(self, evt):
        ''' click on the histogram plot locks/unlocks the crosshair
        on its current position (same idea as the cross lock on the
        main image)
        '''
        self.histLocked = not self.histLocked
        if self.histLocked:
            self.vLineHist.setPen('r')
            self.hLineHist.setPen('r')
        else:
            self.vLineHist.setPen('y')
            self.hLineHist.setPen('y')

    def mouseMovedHist(self, evt):
        ''' move the crosshair along the histogram curve (snapped to the
        actual bin under the mouse) and show its value/counts.
        Does nothing while the crosshair is locked (after a click).
        '''
        if self.histLocked:
            return
        if self.histEdges is None or self.histCounts is None:
            return

        pos = evt[0]  # SignalProxy turns original arguments into a tuple
        vb = self.histPlot.plotItem.vb
        if vb.sceneBoundingRect().contains(pos):
            mousePoint = vb.mapSceneToView(pos)
            x = mousePoint.x()

            # snap to the histogram bin under the mouse
            idx = int(np.searchsorted(self.histEdges, x) - 1)
            idx = int(np.clip(idx, 0, len(self.histCounts) - 1))
            xVal = 0.5 * (self.histEdges[idx] + self.histEdges[idx + 1])
            yVal = self.histCounts[idx]

            self.label_HistMouse.setText(f'value = {xVal:.2f}    counts = {int(yVal)}')
            self.vLineHist.setPos(xVal)
            self.hLineHist.setPos(yVal)
            self.vLineHist.show()
            self.hLineHist.show()
        else:
            self.vLineHist.hide()
            self.hLineHist.hide()

    def Display(self, data):
        ''' compute the histogram of data and update the live plot
        '''
        try:
            arr = np.asarray(data).ravel()
            arr = arr[np.isfinite(arr)]
            if arr.size == 0:
                return
            y, x = np.histogram(arr, bins=self.nbins)
            self.histEdges = x
            self.histCounts = y
            self.curve.setData(x, y)
        except Exception as e:
            print('histogram update error : ', e)

    def closeEvent(self, event):
        ''' when closing the window
        '''
        self.isWinOpen = False
        if self.parentSEE is not None:
            try:
                self.parentSEE.histoImageAction.setChecked(False)
            except Exception:
                pass
        event.accept()


class DialogColorBar(QDialog):
    def __init__(self,xmin=0,xmax=0,parent=None):
        super().__init__()
        
        self.setWindowTitle("Color Bar values")
        self.xmin = xmin
        self.xmax = xmax
        self.isWinOpen = False
        self.parent = parent 
        self.setWindowIcon(QIcon(self.parent.icon+'LOA.png'))
        self.setup()

    def setup(self):
        self.entry1 = QLineEdit(self)
        self.entry2 = QLineEdit(self)

        self.entry1.setText(f'{self.xmin}')
        self.entry2.setText(f'{self.xmax}')

        form_layout = QFormLayout()
        form_layout.addRow("Min value:", self.entry1)
        form_layout.addRow("Max value:", self.entry2)

        # Boutons OK et Annuler
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        # Mise en page principale
        main_layout = QVBoxLayout()
        main_layout.addLayout(form_layout)
        main_layout.addWidget(button_box)
        self.setLayout(main_layout)

    def set_values(self,xmin,xmax):
        self.entry1.setText(f'{xmin}')
        self.entry2.setText(f'{xmax}')   
    
    def accept(self):
        xmin = float(self.entry1.text())
        xmax = float(self.entry2.text())
        self.parent.imh.setLevels([xmin, xmax])
        self.parent.hist.setLevels(xmin, xmax)
        self.parent.hist.setHistogramRange(xmin, xmax)
        self.close()
    
    def get_values(self):
        """Retourne les valeurs saisies."""
        return float(self.entry1.text()), float(self.entry2.text())
    def closeEvent(self, event):
        """ when closing the window
        """
        self.isWinOpen = False
        time.sleep(0.1)
        event.accept()


def runVisu(file=None, path=None):
    from pyqtgraph.Qt.QtWidgets import QApplication
    import sys
    import qdarkstyle
    import visu

    appli = QApplication(sys.argv)
    appli.setStyleSheet(qdarkstyle.load_stylesheet(qt_api='pyqt6'))
    e = visu.visual.SEE(file=file, path=path)
    e.show()
    appli.exec()

if __name__ == "__main__":
    appli = QApplication(sys.argv)
    appli.setStyleSheet(qdarkstyle.load_stylesheet(qt_api='pyqt6'))
    e = SEE(motRSAI=False, spectro= True)
    e.show()
    appli.exec()
