
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog as fd


import os
import sys
import matplotlib
import matplotlib.pyplot as plt
from LicelReader import *
from LicelUtil import *

matplotlib.use('TkAgg')

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends._backend_tk import NavigationToolbar2Tk
from matplotlib.ticker import FuncFormatter, ScalarFormatter

axes = None
figure = None
figure_canvas = None
line1 = None
varline = None
file = None




    
class App(tk.Tk):

    def _get_plot_data(self, ds_index):
        ds = self.file.dataSet[ds_index]
        if self.raw_mode:
            x = np.arange(ds.numBins, dtype=np.float64)
            y = ds.rawData.astype(np.float64)
            xlabel = 'bins'
            ylabel = 'LSB' if ds.dataType in (0, 2) else 'counts'
        else:
            x = ds.x_axis_m()
            y = ds.physData.copy()
            if ds.dataType == 0:
                y = 1000 * y
            xlabel = 'm'
            if ds.dataType == 0:
                ylabel = 'mV'
            elif ds.dataType == 1:
                ylabel = 'MHz'
            else:
                ylabel = 'AU'
        return x, y, xlabel, ylabel

    def draw_Data(self):

        ds = self.varline.current()
        if ds < 0 :
            self.varline.current(0)
            ds = 0
        x, y, xlabel, ylabel = self._get_plot_data(ds)
        if self.line1 == None :
            self.line1, = self.axes.plot(x,y)
        else :
            self.line1.set_xdata(x)
            self.line1.set_ydata(y)
        if self.file.GlobalInfo.overflowDs >= 0 and self.file.dataSet[ds].dataType == 0 :
            overflow = self.file.get_overflow_for_dataset(ds)
            ovf_y = np.where(overflow != 0, y, np.nan)
            if self.ovf_markers is None :
                self.ovf_markers, = self.axes.plot(x, ovf_y, 'ro', markersize=4, fillstyle='none')
            else :
                self.ovf_markers.set_xdata(x)
                self.ovf_markers.set_ydata(ovf_y)
            self.ovf_markers.set_visible(True)
        elif self.ovf_markers is not None :
            self.ovf_markers.set_visible(False)

        # datasets without bins (e.g. powermeter) have nothing to scale to
        if y.size > 0:
            ymin = np.min(y)
            ymax =  np.max(y) + 0.02 * (np.max(y) - np.min(y))
            self.axes.set_ylim(ymin, ymax)
            self.axes.set_xlim(np.min(x), np.max(x))
        if self.raw_mode:
            self.axes.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'0x{int(v):X}'))
        else:
            self.axes.yaxis.set_major_formatter(ScalarFormatter())
            self.axes.ticklabel_format(axis='y', style='plain', useOffset=False)
        L = self.axes.legend([self.line1], [self.file.dataSet[ds].getDescString()])
        plt.setp(L.texts, family='Consolas')
        self.axes.set_title(self.filename)
        self.axes.set_ylabel(ylabel)
        self.axes.set_xlabel(xlabel)
        self.figure_canvas.draw()
    def baseline(self):
        ds = self.varline.current()
        if ds < 0 :
            self.varline.current(0)
            ds = 0
        _, y, _, _ = self._get_plot_data(ds)
        if y.size == 0:
            return
        if self.file.dataSet[ds].dataType == 0 or self.file.dataSet[ds].dataType == 1 :
            base_start = -1000
            base_end = -1
        else:
            base_start = 0
            base_end = 100

        mean = np.median(y[base_start:base_end])
        if (mean > np.median(y[0:100])) :
            base_start = 0
            base_end = 100
            mean =  np.median(y[base_start:base_end])
        self.axes.set_ylim(float(mean + 5 * (np.min(y[base_start:base_end] - mean))),float(mean + 5*(np.max(y[base_start:base_end])  -mean)))
        self.figure_canvas.draw()
    def t0zoom(self):
        ds = self.varline.current()
        if ds < 0 :
            self.varline.current(0)
            ds = 0
        x, y, _, _ = self._get_plot_data(ds)
        if y.size == 0:
            return
        start_idx = 0
        end_idx = min(len(x) - 1, 200)
        self.axes.set_ylim(np.min(y[start_idx:end_idx]), np.max(y[start_idx:end_idx]))
        self.axes.set_xlim(x[start_idx], x[end_idx])
        self.figure_canvas.draw()
    def DreieckZoom(self):
        ds = self.varline.current()
        if ds < 0 :
            self.varline.current(0)
            ds = 0
        x, y, _, _ = self._get_plot_data(ds)
        start_idx = 400
        end_idx = 600
        if y.size <= end_idx:
            return
        self.axes.set_ylim(y[end_idx], y[start_idx])
        self.axes.set_xlim(x[start_idx], x[end_idx])
        self.figure_canvas.draw()
    def toggle_raw(self):
        self.raw_mode = not self.raw_mode
        if hasattr(self, 'file'):
            self.draw_Data()
    def openDataFile(self):
        self.file = LicelFileReader(self.filename)
        self.varline['values'] = self.file.shortDescr
        #self.varline.current(0)
        ds = self.varline.current()
        if ds < 0 :
            self.varline.current(0)
            ds = 0
        self.draw_Data()
        self.lift()
        self.focus_force()

    def select_file(self):
        filetypes = (
            [('All files', '*.*')]
        )

        initialdir = '/'
        if getattr(self, 'filename', None):
            initialdir = os.path.dirname(os.path.abspath(self.filename))
       
        filename = fd.askopenfilename(
            title='Open a file',
            initialdir=initialdir,
            filetypes=filetypes)
        if not filename:
            return

        self.filename = filename
        self.openDataFile()
        
    def change(self, event):
        self.draw_Data()
        self.lift()
        self.focus_force()
    def ds_down(self, event):
         ds = self.varline.current()
         ds += 1
         if ds >= len(self.varline['values']) :
             ds = 0
         self.varline.current(ds)
         self.draw_Data()
    def ds_up(self, event):
         ds = self.varline.current()
         ds -= 1
         if ds < 0 :
             ds = len(self.varline['values']) - 1
         self.varline.current(ds)
         self.draw_Data()
    def _step_file(self, step):
        # move to the next (step = 1) or previous (step = -1) correct file,
        # stay on the current one if there is none. Correct means readable as a
        # Licel file with the first header line naming the file itself
        head, tail = os.path.split(os.path.abspath(self.filename))
        dir_content = os.listdir(head)
        index = dir_content.index(tail) + step
        while 0 <= index < len(dir_content):
            name = dir_content[index]
            path = os.path.join(head, name)
            try:
                header_name = LicelFileReader(path).GlobalInfo.filename
            except Exception:
                header_name = ''
            if header_name.lower() == name.lower():
                self.filename = path
                break
            index += step
        self.openDataFile()
    def nextFile(self,event):
        self._step_file(1)
    def prevFile(self,event):
        self._step_file(-1)

    def __init__(self):
        super().__init__()
        self.title('python min viewer')
        self.resizable(True, True)
        self.geometry('1200x1000')
        
        # open button
        open_button = ttk.Button(
        self,
        text='Open a File',
        command=self.select_file
        )

        # configure the grid
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=50)

        open_button.grid(column=0, row=0, sticky=tk.W, padx=5, pady=5)

        figure = Figure(figsize=(14, 8), dpi=100)

        # create FigureCanvasTkAgg object
        self.figure_canvas = FigureCanvasTkAgg(figure)

        # create the toolbar
        toolbar = NavigationToolbar2Tk(self.figure_canvas, pack_toolbar=False)
        toolbar._key_press = lambda event: None  # Disable toolbar key handling
        # create axes
        self.axes = figure.add_subplot()
        self.figure_canvas.get_tk_widget().grid(column=1, row=0, rowspan= 2, sticky=tk.E, padx=5, pady=5)
        self.figure_canvas.get_tk_widget().config(takefocus=0)
        # Disable matplotlib key handling on the canvas
        self.figure_canvas._tkcanvas.unbind('<Key>')
        toolbar.grid(column=1, row=2, sticky=tk.W, padx=5, pady=5)
        toolbar.config(takefocus=0)
        self.line1 = None
        self.ovf_markers = None
        self.raw_mode = False
        self.varline = ttk.Combobox(self, width = 20, state="readonly") 
        self.varline.grid(column = 0, row = 1, sticky=tk.W, padx=5, pady=5) 
        self.varline['values'] = ['']
        self.varline.current(0)
        self.varline.bind("<<ComboboxSelected>>", lambda event: self.change(event))
        self.varline.bind('<Up>', lambda event: self.ds_up(event) or 'break')
        self.varline.bind('<Down>', lambda event: self.ds_down(event) or 'break')
        self.varline.bind('<space>', lambda event: self.ds_down(event) or 'break')
        self.bind('<Up>', lambda event : self.ds_up(event))
        self.bind('<Down>', lambda event : self.ds_down(event))
        self.bind('<space>', lambda event : self.ds_down(event))
        self.bind('<Right>', lambda event : self.nextFile(event))
        self.bind('<Left>', lambda event : self.prevFile(event))
        self.bind('<b>', lambda event : self.baseline())
        self.bind('<d>', lambda event : self.DreieckZoom())
        self.bind('<t>', lambda event : self.t0zoom())
        self.bind('<r>', lambda event : self.toggle_raw())
        print(sys.argv)
        if len(sys.argv) > 1:
            self.filename = sys.argv[1]
            self.openDataFile()
        else :
           self.select_file()
        self.focus_set()
        
        
if __name__ == '__main__':
    app = App()
    try:
        from ctypes import windll

        windll.shcore.SetProcessDpiAwareness(1)
    finally:
        #keep the window displaying
        app.mainloop()

