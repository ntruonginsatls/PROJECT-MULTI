import sys
import os
import pyvisa

import numpy as np
import pandas as pd

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QPushButton, QFileDialog, QLabel, QComboBox, QLineEdit, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QProgressBar, QSplitter
)
import pyqtgraph as pg


from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas, NavigationToolbar2QT
from matplotlib.figure import Figure
from matplotlib import pyplot as plt

class mesureR_GUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GUI")
        self.resize(1100,620)
        self.initUI()
        self.samples = []
        self.rm = pyvisa.ResourceManager()
        self.inst = None 
        # ------------------------
        # STATE
        # ------------------------
        self.data_time = []
        self.data_res = []
        self.counter = 0
        self.running = False

    def initUI(self):
        main_layout = QVBoxLayout()

        #----------------Add Widget---------------------#

        #-----Block_seting-----#
        Group_setting = QGroupBox("Setting")
        Group_setting_layout = QFormLayout(Group_setting)
       
        self.Res_unit_box = QComboBox()
        self.Res_unit_box.addItems(["1MΩ", "10MΩ", "0.1GΩ","1GΩ","10GΩ","0.1TΩ","1TΩ"])
        self.Res_unit_box.setFixedWidth(100)  

        hbox1=QHBoxLayout()                            
        
        self.display_val_box= QComboBox()
        self.display_val_box.addItems(["R","ΔR/R0"])
        self.display_val_box.setFixedWidth(100)
        self.display_val_box.currentTextChanged.connect(self.on_mode_change)

        hbox1.addWidget(self.display_val_box)
        #hbox1.addWidget(QLabel("     Value R0 = "))
        self.value_R0 = QLineEdit()
        self.value_R0.setVisible(False) 
        self.value_R0.setPlaceholderText("Value R0 = ")

        hbox1.addWidget(self.value_R0)
        hbox1.addStretch()
        self.value_R0.setFixedWidth(194)

        Group_setting_layout.addRow("Resistance range:", self.Res_unit_box)      
        Group_setting_layout.addRow("Display value: ",hbox1)
        
        self.ID_instrum = QLineEdit("USB0::0x2A8D::0x9A01::MY61390914::INSTR")
        self.ID_instrum.setPlaceholderText("Multimeter ID")
        self.ID_instrum.setFixedWidth(300)

        hbox2 = QHBoxLayout()                            #group 2 btn connect and disconnect (line 3)
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setFixedWidth(100)
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.setFixedWidth(100)

        hbox2.addWidget(self.ID_instrum)
        hbox2.addWidget(self.connect_btn)
        hbox2.addWidget(self.disconnect_btn) 
        Group_setting_layout.addRow("ID Instrument :", hbox2)

        self.connect_btn.clicked.connect(self.connect_instrument)
        self.disconnect_btn.clicked.connect(self.disconnect_instrument)

        #-----Block_Mesure--------#
        Group_mesure=QGroupBox("Mesure")
        Group_run_layout = QFormLayout(Group_mesure)

        self.start_btn = QPushButton("Start")
        self.stop_btn = QPushButton("Stop")

        Group_run_layout.addWidget(self.start_btn)
        Group_run_layout.addWidget(self.stop_btn)

        self.start_btn.clicked.connect(self.drawgraph)
        self.stop_btn.clicked.connect(self.stopdraw)

        #------Save-exit----------#

        Group_save_exit = QGroupBox("Save data")
        Group_save_exit_layout = QFormLayout(Group_save_exit)

        self.save_btn = QPushButton("Save")
        self.exit_btn = QPushButton("Exit")

        Group_save_exit_layout.addWidget(self.save_btn)
        Group_save_exit_layout.addWidget(self.exit_btn)

        self.save_btn.clicked.connect(self.save_data)
        self.exit_btn.clicked.connect(self.close)
        #--------show-groups-layout-----------#
        profiles_layout = QHBoxLayout()
        profiles_layout.addWidget(Group_setting)
        profiles_layout.addWidget(Group_mesure)
        profiles_layout.addWidget(Group_save_exit)
        
        main_layout.addLayout(profiles_layout)
        #--------Zone-plot-graph--------------#
        plot_widget = QWidget()
        plot_layout = QVBoxLayout(plot_widget)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.showGrid(x=True, y=True)
        self.plot_widget.setLabel("left", "Resistance")
        self.plot_widget.setLabel("bottom", "Time (s)")
        self.curve = self.plot_widget.plot([], [], pen="y", width=2)
        plot_layout.addWidget(self.plot_widget)

        #-----------------------------------------------------------------
        self.setLayout(main_layout)
    
    #__________________________________________________________________#
    #__________________FUNCTION________________________________________#
    #__________________________________________________________________#

    def connect_instrument(self):
        rm = pyvisa.ResourceManager()
        try:
            self.inst=rm.open_resource(self.ID_instrum.text())
            QMessageBox.information(self, "Success", "Instrument connected")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"{e}")

    def disconnect_instrument(self):
        try:
            self.inst.close()
            QMessageBox.information(self, "Success", "Instrument disconnected")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"{e}")

    def on_mode_change(self, text):
        if text == "ΔR/R0":
            self.value_R0.setVisible(True)     
        else:
            self.value_R0.setVisible(False) 

    def plot_graph(self):
        # delete, reset graph
        self.canvas.figure.clf()
        ax = self.canvas.figure.add_subplot(111)
        #______________________________

        #______________________________

        # Mettre à jour la toolbar après le plot
        self.canvas.figure.tight_layout()
        self.toolbar.update()
        self.canvas.draw()

    def drawgraph(self):
        print("draw ok")
    def stopdraw(self):
        print("stop draw ok")
    def save_data(self):
        print("save ok")
    def exit_GUI(self):
        print("exit ok")

    def measure_resistance_n_points(
        self,
        n_points: int = 100,
        period_s: float = 0.1,
        nplc: float = 0.01,
        #use_source: bool = True,
        #source_voltage: float = 1.0,
    ) -> list[float]:
        
        inst = self.inst
        if inst is None:
            raise RuntimeError("Instrument chưa được kết nối (self.inst is None).")

        # Reset before mesure
        inst.write("*CLS")
        inst.write(":ABOR")

        # setup mode mesure resistance
        inst.write('*RST')
        inst.write(':SENS:FUNC "RES"')
        inst.write(f":SENS:RES:NPLC {nplc}")
        inst.write(":SENS:RES:RANG:AUTO ON")

        # Source input ON
        inst.write(":INP ON")
        inst.write(":OUTP ON")

        # Configure the trace memory
        inst.write(":TRAC:CLE")
        inst.write(f":TRAC:POIN {n_points}")
        inst.write(":TRAC:FEED SENS")
        inst.write(":TRAC:FEED:CONT NEXT")

        # Internal trigger
        inst.write(":TRIG:SOUR TIM")
        inst.write(f":TRIG:TIM {period_s}")
        inst.write(f":TRIG:COUN {n_points}")

        # start mesure
        inst.write(":INIT")

        # Wait for the measurement to finish
        inst.query("*OPC?")   # blocking, until completed

        # Read data
        raw = inst.query(":TRAC:DATA?")
        values: list[float] = []
        for x in raw.strip().split(','):
            if not x:
                continue
            try:
                v = float(x)
                # delete value overrange 9.9999E37 if any
                if abs(v) > 1e37:
                    continue
                values.append(v)
            except ValueError:
                continue
        return values


if __name__ == "__main__":
    app = QApplication(sys.argv)
    gui = mesureR_GUI()
    gui.show()
    sys.exit(app.exec_())