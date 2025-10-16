import tkinter as tk
from tkinter import ttk, font, messagebox
from datetime import datetime, timedelta
import requests
import pytz
from PIL import Image, ImageTk
import io
import pyttsx3
import threading
import time


class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Weather Forecast Pro")
        self.root.geometry("900x750")
        self.root.minsize(850, 650)
        self.root.configure(bg="#0a192f")

        # API configuration - FIXED TYPO HERE
        self.API_KEY = "083951aeed3e933ac145cf48b8d4aa9c"
        self.BASE_URL = "http://api.openweathermap.org/data/2.5/weather"
        self.FORECAST_URL = "http://api.openweathermap.org/data/2.5/forecast"  # Corrected spelling

        # Default settings
        self.unit_system = "metric"
        self.theme_mode = "dark"
        self.current_location = None
        self.weather_data = None
        self.forecast_data = None
        self.last_update = None
        self.timezone = pytz.utc
        self.is_loading = False
        self.loading_frames = ["⣾", "⣽", "⣻", "⢿", "⡿", "⣟", "⣯", "⣷"]
        self.loading_index = 0

        # Create fonts
        self.title_font = font.Font(family="Segoe UI", size=24, weight="bold")
        self.header_font = font.Font(family="Segoe UI", size=16, weight="bold")
        self.normal_font = font.Font(family="Segoe UI", size=12)
        self.small_font = font.Font(family="Segoe UI", size=10)
        self.temp_font = font.Font(family="Segoe UI", size=48, weight="bold")
        self.sub_font = font.Font(family="Segoe UI", size=14)

        # Create scrollable container
        self.create_scrollable_container()

        # Create main UI
        self.create_widgets()

        # Apply theme
        self.apply_dark_theme()

        # Start processes
        self.get_location()
        self.update_clock()

    def create_scrollable_container(self):
        """Create scrollable container"""
        self.main_frame = tk.Frame(self.root, bg="#0a192f")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self.main_frame, bg="#0a192f", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.scrollbar = ttk.Scrollbar(
            self.main_frame,
            orient=tk.VERTICAL,
            command=self.canvas.yview
        )
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.bind(
            '<Configure>',
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.content_frame = tk.Frame(self.canvas, bg="#0a192f")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.content_frame, anchor="nw")

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.content_frame.bind("<Configure>", self._on_frame_configure)

    def _on_mousewheel(self, event):
        """Mouse wheel scrolling"""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_frame_configure(self, event=None):
        """Update scroll region"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())

    def create_widgets(self):
        """Create all UI widgets"""
        # Header section
        self.header_frame = tk.Frame(self.content_frame, bg="#112240", height=80, padx=20)
        self.header_frame.pack(fill=tk.X, padx=0, pady=0)

        left_header = tk.Frame(self.header_frame, bg="#112240")
        left_header.pack(side=tk.LEFT, fill=tk.Y)

        self.title_label = tk.Label(
            left_header,
            text="Weather Forecast Pro",
            font=self.title_font,
            bg="#112240",
            fg="#64ffda"
        )
        self.title_label.pack(side=tk.LEFT, padx=(0, 20), pady=10)

        self.update_label = tk.Label(
            left_header,
            text="Last updated: Never",
            font=self.small_font,
            bg="#112240",
            fg="#c5cbe3"
        )
        self.update_label.pack(side=tk.LEFT, padx=10, pady=10)

        right_header = tk.Frame(self.header_frame, bg="#112240")
        right_header.pack(side=tk.RIGHT, fill=tk.Y)

        self.theme_btn = tk.Button(
            right_header,
            text="🌙",
            font=self.header_font,
            command=self.toggle_theme,
            bg="#0a192f",
            fg="#64ffda",
            relief=tk.FLAT,
            bd=0,
            padx=8
        )
        self.theme_btn.pack(side=tk.RIGHT, padx=10, pady=10)

        self.unit_btn = tk.Button(
            right_header,
            text="°C",
            font=self.header_font,
            command=self.toggle_units,
            bg="#0a192f",
            fg="#64ffda",
            relief=tk.FLAT,
            bd=0,
            padx=8
        )
        self.unit_btn.pack(side=tk.RIGHT, padx=10, pady=10)

        # Search section
        self.search_frame = tk.Frame(self.content_frame, bg="#0a192f", padx=20, pady=10)
        self.search_frame.pack(fill=tk.X)

        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            self.search_frame,
            textvariable=self.search_var,
            font=self.normal_font,
            width=30,
            bg="#172a45",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#64ffda",
            highlightcolor="#64ffda"
        )
        self.search_entry.pack(side=tk.LEFT, padx=(0, 10), pady=5, ipady=5)
        self.search_entry.bind("<Return>", self.search_weather)

        self.search_btn = tk.Button(
            self.search_frame,
            text="🔍 Search",
            font=self.normal_font,
            command=self.search_weather,
            bg="#64ffda",
            fg="#0a192f",
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=4
        )
        self.search_btn.pack(side=tk.LEFT, padx=(0, 10), pady=5)

        self.location_btn = tk.Button(
            self.search_frame,
            text="📍 Current Location",
            font=self.normal_font,
            command=self.get_location,
            bg="#1e3a5f",
            fg="#ffffff",
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=4
        )
        self.location_btn.pack(side=tk.LEFT, padx=(0, 10), pady=5)

        self.refresh_btn = tk.Button(
            self.search_frame,
            text="🔄 Refresh",
            font=self.normal_font,
            command=self.refresh_weather,
            bg="#1e3a5f",
            fg="#ffffff",
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=4
        )
        self.refresh_btn.pack(side=tk.LEFT, pady=5)

        # Current weather section
        self.display_frame = tk.Frame(self.content_frame, bg="#0a192f", padx=20, pady=0)
        self.display_frame.pack(fill=tk.BOTH, expand=True)

        self.current_frame = tk.Frame(self.display_frame, bg="#112240", bd=0, relief=tk.FLAT)
        self.current_frame.pack(fill=tk.X, pady=(0, 15))

        top_frame = tk.Frame(self.current_frame, bg="#112240")
        top_frame.pack(fill=tk.X, padx=20, pady=(20, 10))

        self.city_label = tk.Label(
            top_frame,
            text="Detecting location...",
            font=self.header_font,
            bg="#112240",
            fg="#ffffff",
            anchor=tk.W
        )
        self.city_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.datetime_label = tk.Label(
            top_frame,
            text="",
            font=self.sub_font,
            bg="#112240",
            fg="#c5cbe3",
            anchor=tk.E
        )
        self.datetime_label.pack(side=tk.RIGHT)

        middle_frame = tk.Frame(self.current_frame, bg="#112240")
        middle_frame.pack(fill=tk.X, padx=20, pady=10)

        # Left: Weather icon
        self.weather_icon_frame = tk.Frame(middle_frame, bg="#112240")
        self.weather_icon_frame.pack(side=tk.LEFT, padx=(0, 20))
        self.weather_icon_label = tk.Label(self.weather_icon_frame, bg="#112240")
        self.weather_icon_label.pack()

        # Middle: Temperature and condition
        self.temp_frame = tk.Frame(middle_frame, bg="#112240")
        self.temp_frame.pack(side=tk.LEFT, padx=(0, 30))

        self.temp_label = tk.Label(
            self.temp_frame,
            text="--°",
            font=self.temp_font,
            bg="#112240",
            fg="#ffffff"
        )
        self.temp_label.pack(anchor=tk.W)

        self.condition_label = tk.Label(
            self.temp_frame,
            text="Loading weather data...",
            font=self.header_font,
            bg="#112240",
            fg="#64ffda",
            anchor=tk.W
        )
        self.condition_label.pack(anchor=tk.W, pady=(5, 0))

        # Right: Weather details
        details_frame = tk.Frame(middle_frame, bg="#112240")
        details_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.feels_like_label = tk.Label(
            details_frame,
            text="Feels like: --°",
            font=self.normal_font,
            bg="#112240",
            fg="#c5cbe3",
            anchor=tk.W
        )
        self.feels_like_label.pack(fill=tk.X, pady=(0, 5))

        self.humidity_label = tk.Label(
            details_frame,
            text="Humidity: --%",
            font=self.normal_font,
            bg="#112240",
            fg="#c5cbe3",
            anchor=tk.W
        )
        self.humidity_label.pack(fill=tk.X, pady=(0, 5))

        self.wind_label = tk.Label(
            details_frame,
            text="Wind: --",
            font=self.normal_font,
            bg="#112240",
            fg="#c5cbe3",
            anchor=tk.W
        )
        self.wind_label.pack(fill=tk.X, pady=(0, 5))

        self.pressure_label = tk.Label(
            details_frame,
            text="Pressure: -- hPa",
            font=self.normal_font,
            bg="#112240",
            fg="#c5cbe3",
            anchor=tk.W
        )
        self.pressure_label.pack(fill=tk.X, pady=(0, 5))

        # Hourly forecast section
        self.hourly_frame = tk.LabelFrame(
            self.display_frame,
            text="24-Hour Forecast",
            font=self.header_font,
            bg="#0a192f",
            fg="#64ffda",
            bd=0,
            relief=tk.FLAT,
            padx=5,
            pady=5
        )
        self.hourly_frame.pack(fill=tk.X, pady=(0, 15))

        # Canvas for horizontal scrolling
        self.hourly_canvas = tk.Canvas(
            self.hourly_frame,
            bg="#0a192f",
            height=140,
            highlightthickness=0
        )
        self.hourly_scrollbar = ttk.Scrollbar(
            self.hourly_frame,
            orient=tk.HORIZONTAL,
            command=self.hourly_canvas.xview
        )
        self.hourly_canvas.configure(xscrollcommand=self.hourly_scrollbar.set)

        self.hourly_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.hourly_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.hourly_container = tk.Frame(self.hourly_canvas, bg="#0a192f")
        self.hourly_canvas_window = self.hourly_canvas.create_window(
            (0, 0),
            window=self.hourly_container,
            anchor="nw"
        )

        self.hourly_container.bind(
            "<Configure>",
            lambda e: self.hourly_canvas.configure(scrollregion=self.hourly_canvas.bbox("all"))
        )

        # Daily forecast section
        self.forecast_frame = tk.LabelFrame(
            self.display_frame,
            text="5-Day Forecast",
            font=self.header_font,
            bg="#0a192f",
            fg="#64ffda",
            bd=0,
            relief=tk.FLAT
        )
        self.forecast_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.forecast_container = tk.Frame(self.forecast_frame, bg="#0a192f")
        self.forecast_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.forecast_days = []
        for i in range(5):
            day_frame = tk.Frame(self.forecast_container, bg="#112240", bd=0,
                                 relief=tk.FLAT, padx=10, pady=10)
            day_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
            self.forecast_days.append(day_frame)

            day_name = tk.Label(day_frame, text="--", font=self.normal_font,
                                bg="#112240", fg="#ffffff")
            day_name.pack(pady=(5, 10))

            day_icon = tk.Label(day_frame, bg="#112240")
            day_icon.pack()

            day_temp = tk.Label(day_frame, text="--°", font=self.normal_font,
                                bg="#112240", fg="#64ffda")
            day_temp.pack(pady=10)

            day_condition = tk.Label(day_frame, text="--", font=self.small_font,
                                     bg="#112240", fg="#c5cbe3", wraplength=100)
            day_condition.pack(pady=(0, 5))

            day_minmax = tk.Label(day_frame, text="H: --° L: --°", font=self.small_font,
                                  bg="#112240", fg="#c5cbe3")
            day_minmax.pack()

        # Audio button
        self.audio_btn = tk.Button(
            self.content_frame,
            text="🔊 Read Weather Aloud",
            font=self.normal_font,
            command=self.speak_weather,
            bg="#1e3a5f",
            fg="#ffffff",
            relief=tk.FLAT,
            bd=0,
            padx=20,
            pady=8
        )
        self.audio_btn.pack(side=tk.BOTTOM, pady=(0, 15))

        # Status bar
        self.status_var = tk.StringVar()
        self.status_bar = tk.Label(
            self.content_frame,
            textvariable=self.status_var,
            bd=0,
            relief=tk.FLAT,
            anchor=tk.W,
            font=self.small_font,
            bg="#0a192f",
            fg="#64ffda"
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X, pady=(0, 5))
        self.status_var.set("Ready to fetch weather data")

        # Loading animation
        self.loading_label = tk.Label(
            self.content_frame,
            text="",
            font=("Arial", 20),
            bg="#0a192f",
            fg="#64ffda",
            anchor=tk.CENTER
        )

    def show_loading(self):
        """Show loading animation"""
        self.is_loading = True
        self.loading_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        self.update_loading()

        # Disable buttons during loading
        self.search_btn.config(state=tk.DISABLED)
        self.location_btn.config(state=tk.DISABLED)
        self.refresh_btn.config(state=tk.DISABLED)
        self.unit_btn.config(state=tk.DISABLED)
        self.audio_btn.config(state=tk.DISABLED)
        self.theme_btn.config(state=tk.DISABLED)

    def hide_loading(self):
        """Hide loading animation"""
        self.is_loading = False
        self.loading_label.place_forget()

        # Re-enable buttons
        self.search_btn.config(state=tk.NORMAL)
        self.location_btn.config(state=tk.NORMAL)
        self.refresh_btn.config(state=tk.NORMAL)
        self.unit_btn.config(state=tk.NORMAL)
        self.audio_btn.config(state=tk.NORMAL)
        self.theme_btn.config(state=tk.NORMAL)

    def update_loading(self):
        """Update loading animation frames"""
        if self.is_loading:
            self.loading_label.config(text=self.loading_frames[self.loading_index])
            self.loading_index = (self.loading_index + 1) % len(self.loading_frames)
            self.root.after(100, self.update_loading)

    def apply_dark_theme(self):
        """Apply dark theme"""
        # Backgrounds
        self.root.configure(bg="#0a192f")
        self.main_frame.configure(bg="#0a192f")
        self.canvas.configure(bg="#0a192f")
        self.content_frame.configure(bg="#0a192f")
        self.header_frame.configure(bg="#112240")
        self.search_frame.configure(bg="#0a192f")
        self.display_frame.configure(bg="#0a192f")
        self.current_frame.configure(bg="#112240")
        self.hourly_frame.configure(bg="#0a192f")
        self.forecast_frame.configure(bg="#0a192f")
        self.forecast_container.configure(bg="#0a192f")
        self.status_bar.configure(bg="#0a192f", fg="#64ffda")
        self.hourly_canvas.configure(bg="#0a192f")
        self.hourly_container.configure(bg="#0a192f")
        self.loading_label.configure(bg="#0a192f", fg="#64ffda")

        # Widgets
        self.search_entry.configure(bg="#172a45", fg="#ffffff",
                                    highlightbackground="#1e3a5f", highlightcolor="#1e3a5f")
        self.search_btn.configure(bg="#64ffda", fg="#0a192f")
        self.location_btn.configure(bg="#1e3a5f", fg="#ffffff")
        self.refresh_btn.configure(bg="#1e3a5f", fg="#ffffff")
        self.audio_btn.configure(bg="#1e3a5f", fg="#ffffff")

        # Labels
        self.title_label.configure(bg="#112240", fg="#64ffda")
        self.update_label.configure(bg="#112240", fg="#c5cbe3")
        self.city_label.configure(bg="#112240", fg="#ffffff")
        self.datetime_label.configure(bg="#112240", fg="#c5cbe3")
        self.weather_icon_frame.configure(bg="#112240")
        self.weather_icon_label.configure(bg="#112240")
        self.temp_frame.configure(bg="#112240")
        self.temp_label.configure(bg="#112240", fg="#ffffff")
        self.condition_label.configure(bg="#112240", fg="#64ffda")
        self.feels_like_label.configure(bg="#112240", fg="#c5cbe3")
        self.humidity_label.configure(bg="#112240", fg="#c5cbe3")
        self.wind_label.configure(bg="#112240", fg="#c5cbe3")
        self.pressure_label.configure(bg="#112240", fg="#c5cbe3")

        # Forecast days
        for day_frame in self.forecast_days:
            day_frame.configure(bg="#112240")
            for widget in day_frame.winfo_children():
                if isinstance(widget, tk.Label):
                    widget.configure(bg="#112240", fg=widget.cget("fg"))

    def toggle_theme(self):
        """Toggle between light/dark themes"""
        if self.theme_mode == "light":
            self.theme_mode = "dark"
            self.theme_btn.config(text="🌙")
            self.apply_dark_theme()
        else:
            self.theme_mode = "light"
            self.theme_btn.config(text="☀️")
            # Light theme
            self.root.configure(bg="#f5f7fa")
            self.main_frame.configure(bg="#f5f7fa")
            self.canvas.configure(bg="#f5f7fa")
            self.content_frame.configure(bg="#f5f7fa")
            self.header_frame.configure(bg="#4a69bd")
            self.search_frame.configure(bg="#f5f7fa")
            self.display_frame.configure(bg="#f5f7fa")
            self.current_frame.configure(bg="#ffffff")
            self.hourly_frame.configure(bg="#f5f7fa")
            self.forecast_frame.configure(bg="#f5f7fa")
            self.forecast_container.configure(bg="#f5f7fa")
            self.status_bar.configure(bg="#f5f7fa", fg="#4a69bd")
            self.hourly_canvas.configure(bg="#f5f7fa")
            self.hourly_container.configure(bg="#f5f7fa")
            self.loading_label.configure(bg="#f5f7fa", fg="#4a69bd")

            self.search_entry.configure(bg="#ffffff", fg="#333333",
                                        highlightbackground="#4a69bd", highlightcolor="#4a69bd")
            self.search_btn.configure(bg="#4a69bd", fg="#ffffff")
            self.location_btn.configure(bg="#6a89cc", fg="#ffffff")
            self.refresh_btn.configure(bg="#6a89cc", fg="#ffffff")
            self.audio_btn.configure(bg="#4a69bd", fg="#ffffff")

            self.title_label.configure(bg="#4a69bd", fg="#ffffff")
            self.update_label.configure(bg="#4a69bd", fg="#e0e7ff")
            self.city_label.configure(bg="#ffffff", fg="#333333")
            self.datetime_label.configure(bg="#ffffff", fg="#666666")
            self.weather_icon_frame.configure(bg="#ffffff")
            self.weather_icon_label.configure(bg="#ffffff")
            self.temp_frame.configure(bg="#ffffff")
            self.temp_label.configure(bg="#ffffff", fg="#333333")
            self.condition_label.configure(bg="#ffffff", fg="#4a69bd")
            self.feels_like_label.configure(bg="#ffffff", fg="#666666")
            self.humidity_label.configure(bg="#ffffff", fg="#666666")
            self.wind_label.configure(bg="#ffffff", fg="#666666")
            self.pressure_label.configure(bg="#ffffff", fg="#666666")

            for day_frame in self.forecast_days:
                day_frame.configure(bg="#ffffff")
                for widget in day_frame.winfo_children():
                    if isinstance(widget, tk.Label):
                        if "°" in widget.cget("text"):
                            widget.configure(bg="#ffffff", fg="#4a69bd")
                        elif "H:" in widget.cget("text"):
                            widget.configure(bg="#ffffff", fg="#666666")
                        else:
                            widget.configure(bg="#ffffff", fg="#333333")

    def toggle_units(self):
        """Toggle between metric/imperial"""
        if self.unit_system == "metric":
            self.unit_system = "imperial"
            self.unit_btn.config(text="°F")
        else:
            self.unit_system = "metric"
            self.unit_btn.config(text="°C")

        if self.current_location:
            self.fetch_weather(self.current_location)

    def get_location(self):
        """Get current location"""
        self.status_var.set("Detecting location...")
        self.root.update()
        self.show_loading()

        try:
            response = requests.get('https://ipinfo.io/json', timeout=5)
            if response.status_code == 200:
                location_data = response.json()
                city = location_data.get('city')
                if city:
                    self.current_location = city
                    self.fetch_weather(city)
                    return
            messagebox.showwarning("Location Error", "Could not detect your location. Please enter a city name.")
            self.status_var.set("Location detection failed")
            self.hide_loading()
        except Exception as e:
            messagebox.showerror("Location Error", f"Error detecting location: {str(e)}")
            self.status_var.set("Error during location detection")
            self.hide_loading()

    def refresh_weather(self):
        """Refresh weather data"""
        if self.current_location:
            self.fetch_weather(self.current_location)
        else:
            messagebox.showinfo("Refresh", "Please select a location first.")

    def search_weather(self, event=None):
        """Search for weather by city"""
        city = self.search_var.get().strip()
        if city:
            self.current_location = city
            self.fetch_weather(city)
        else:
            messagebox.showinfo("Search", "Please enter a city name.")

    def fetch_weather(self, location):
        """Fetch weather data from API"""
        self.status_var.set(f"Fetching weather for {location}...")
        self.root.update()
        self.show_loading()

        # Reset UI
        self.city_label.config(text=f"Getting weather for {location}...")
        self.temp_label.config(text="--°")
        self.condition_label.config(text="Loading...")
        self.weather_icon_label.config(image="")
        self.update_label.config(text="Last updated: --")

        try:
            # Current weather
            params = {
                'q': location,
                'units': self.unit_system,
                'appid': self.API_KEY
            }
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            self.weather_data = response.json()

            # Forecast - FIXED TYPO HERE
            forecast_params = {
                'q': location,
                'units': self.unit_system,
                'appid': self.API_KEY
            }
            forecast_response = requests.get(self.FORECAST_URL, params=forecast_params,
                                             timeout=10)  # Corrected spelling
            forecast_response.raise_for_status()
            self.forecast_data = forecast_response.json()

            # Update UI
            self.update_weather_display()
            self.status_var.set(f"Weather data for {location} loaded")
            self.last_update = time.time()
            self.update_last_update()
            self.hide_loading()

        except requests.exceptions.RequestException as e:
            messagebox.showerror("API Error", f"Failed to fetch weather data: {str(e)}")
            self.status_var.set("Error fetching weather data")
            self.city_label.config(text="Failed to get weather data")
            self.hide_loading()
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")
            self.status_var.set("Error occurred")
            self.city_label.config(text="Error occurred")
            self.hide_loading()

    def update_last_update(self):
        """Update last updated label"""
        if self.last_update:
            elapsed = int(time.time() - self.last_update)
            minutes, seconds = divmod(elapsed, 60)

            if minutes == 0:
                time_str = f"Last updated: {seconds} seconds ago"
            else:
                time_str = f"Last updated: {minutes} minutes ago"

            self.update_label.config(text=time_str)

        self.root.after(10000, self.update_last_update)

    def update_weather_display(self):
        """Update UI with weather data"""
        if not self.weather_data:
            return

        # Extract data
        city = self.weather_data['name']
        country = self.weather_data['sys']['country']
        temp = self.weather_data['main']['temp']
        feels_like = self.weather_data['main']['feels_like']
        humidity = self.weather_data['main']['humidity']
        pressure = self.weather_data['main']['pressure']
        wind_speed = self.weather_data['wind']['speed']
        condition = self.weather_data['weather'][0]['main']
        description = self.weather_data['weather'][0]['description']
        icon_code = self.weather_data['weather'][0]['icon']

        # Timezone
        if 'timezone' in self.weather_data:
            self.timezone = pytz.FixedOffset(self.weather_data['timezone'] / 60)
        else:
            self.timezone = pytz.utc

        # Update UI
        self.city_label.config(text=f"{city}, {country}")
        self.update_clock(self.timezone)

        unit_symbol = "°C" if self.unit_system == "metric" else "°F"
        self.temp_label.config(text=f"{temp:.1f}{unit_symbol}")
        self.condition_label.config(text=f"{condition} - {description.capitalize()}")
        self.feels_like_label.config(text=f"Feels like: {feels_like:.1f}{unit_symbol}")
        self.humidity_label.config(text=f"Humidity: {humidity}%")
        self.pressure_label.config(text=f"Pressure: {pressure} hPa")

        wind_unit = "km/h" if self.unit_system == "metric" else "mph"
        self.wind_label.config(text=f"Wind: {wind_speed} {wind_unit}")

        self.load_weather_icon(icon_code)
        self.update_forecast_display()
        self.update_hourly_forecast()

    def load_weather_icon(self, icon_code):
        """Load weather icon"""
        try:
            icon_url = f"http://openweathermap.org/img/wn/{icon_code}@2x.png"
            response = requests.get(icon_url, timeout=5)
            image_data = response.content
            image = Image.open(io.BytesIO(image_data))
            photo = ImageTk.PhotoImage(image)
            self.weather_icon_label.config(image=photo)
            self.weather_icon_label.image = photo
        except Exception as e:
            print(f"Error loading icon: {e}")
            self.weather_icon_label.config(text="☁️", font=("Arial", 48),
                                           fg="#ffffff" if self.theme_mode == "dark" else "#333333")

    def update_forecast_display(self):
        """Update 5-day forecast"""
        if not self.forecast_data:
            return

        # Group forecast by day
        daily_forecast = {}
        for item in self.forecast_data['list']:
            date = datetime.fromtimestamp(item['dt']).strftime('%Y-%m-%d')
            if date not in daily_forecast:
                daily_forecast[date] = []
            daily_forecast[date].append(item)

        # Get next 5 days
        dates = sorted(daily_forecast.keys())
        if len(dates) > 5:
            dates = dates[:5]

        for i, date in enumerate(dates):
            if i >= 5:
                break

            day_data = daily_forecast[date]
            day_name = datetime.strptime(date, '%Y-%m-%d').strftime('%a')
            if i == 0:
                day_name = "Today"

            temps = [data['main']['temp'] for data in day_data]
            min_temp = min(temps)
            max_temp = max(temps)

            conditions = [data['weather'][0]['main'] for data in day_data]
            most_common_condition = max(set(conditions), key=conditions.count)

            icon_code = None
            for data in day_data:
                time_str = datetime.fromtimestamp(data['dt']).strftime('%H')
                if time_str == '12':
                    icon_code = data['weather'][0]['icon']
                    break
            if not icon_code:
                icon_code = day_data[0]['weather'][0]['icon']

            day_frame = self.forecast_days[i]
            for widget in day_frame.winfo_children():
                widget.destroy()

            tk.Label(
                day_frame,
                text=day_name,
                font=self.normal_font,
                bg=day_frame.cget("bg"),
                fg="#ffffff" if self.theme_mode == "dark" else "#333333"
            ).pack(pady=(5, 10))

            try:
                icon_url = f"http://openweathermap.org/img/wn/{icon_code}@2x.png"
                response = requests.get(icon_url, timeout=5)
                image_data = response.content
                image = Image.open(io.BytesIO(image_data))
                image = image.resize((50, 50), Image.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                icon_label = tk.Label(day_frame, image=photo, bg=day_frame.cget("bg"))
                icon_label.image = photo
                icon_label.pack()
            except Exception as e:
                tk.Label(
                    day_frame,
                    text="☁️",
                    font=("Arial", 24),
                    bg=day_frame.cget("bg"),
                    fg="#ffffff" if self.theme_mode == "dark" else "#333333"
                ).pack()

            unit_symbol = "°C" if self.unit_system == "metric" else "°F"
            temp_text = f"{max_temp:.0f}{unit_symbol}"
            tk.Label(
                day_frame,
                text=temp_text,
                font=self.normal_font,
                bg=day_frame.cget("bg"),
                fg="#64ffda" if self.theme_mode == "dark" else "#4a69bd"
            ).pack(pady=10)

            tk.Label(
                day_frame,
                text=most_common_condition,
                font=self.small_font,
                bg=day_frame.cget("bg"),
                fg="#c5cbe3" if self.theme_mode == "dark" else "#666666",
                wraplength=100
            ).pack(pady=(0, 5))

            minmax_text = f"H: {max_temp:.0f}{unit_symbol} L: {min_temp:.0f}{unit_symbol}"
            tk.Label(
                day_frame,
                text=minmax_text,
                font=self.small_font,
                bg=day_frame.cget("bg"),
                fg="#c5cbe3" if self.theme_mode == "dark" else "#666666"
            ).pack()

    def update_hourly_forecast(self):
        """Update 24-hour forecast with enhanced UI"""
        if not self.forecast_data or not self.timezone:
            return

        # Clear existing
        for widget in self.hourly_container.winfo_children():
            widget.destroy()

        # Get current time
        now_utc = datetime.utcnow().replace(tzinfo=pytz.utc)

        # Get next 24 hours
        hourly_forecasts = []
        for forecast in self.forecast_data['list']:
            forecast_time = datetime.utcfromtimestamp(forecast['dt']).replace(tzinfo=pytz.utc)
            if forecast_time < now_utc:
                continue

            local_time = forecast_time.astimezone(self.timezone)
            rain_chance = forecast.get('pop', 0) * 100

            hourly_forecasts.append({
                'time': local_time,
                'temp': forecast['main']['temp'],
                'icon': forecast['weather'][0]['icon'],
                'condition': forecast['weather'][0]['main'],
                'rain_chance': rain_chance
            })

            if len(hourly_forecasts) >= 8:
                break

        # Create forecast items
        for forecast in hourly_forecasts:
            # Create hour frame with fixed dimensions
            hour_frame = tk.Frame(
                self.hourly_container,
                bg="#112240" if self.theme_mode == "dark" else "#ffffff",
                width=90,
                height=120,
                padx=5,
                pady=8
            )
            hour_frame.pack_propagate(False)
            hour_frame.pack(side=tk.LEFT, padx=5, pady=5)

            # Time (24-hour format)
            time_label = tk.Label(
                hour_frame,
                text=forecast['time'].strftime("%H:%M"),
                font=self.normal_font,
                bg=hour_frame.cget("bg"),
                fg="#ffffff" if self.theme_mode == "dark" else "#333333"
            )
            time_label.pack(pady=(0, 5))

            # Weather icon
            try:
                icon_url = f"http://openweathermap.org/img/wn/{forecast['icon']}@2x.png"
                response = requests.get(icon_url, timeout=5)
                image_data = response.content
                image = Image.open(io.BytesIO(image_data))
                image = image.resize((40, 40), Image.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                icon_label = tk.Label(hour_frame, image=photo, bg=hour_frame.cget("bg"))
                icon_label.image = photo
                icon_label.pack(pady=5)
            except Exception as e:
                tk.Label(
                    hour_frame,
                    text="☁️",
                    font=("Arial", 18),
                    bg=hour_frame.cget("bg"),
                    fg="#ffffff" if self.theme_mode == "dark" else "#333333"
                ).pack(pady=5)

            # Temperature
            unit_symbol = "°C" if self.unit_system == "metric" else "°F"
            temp_label = tk.Label(
                hour_frame,
                text=f"{forecast['temp']:.0f}{unit_symbol}",
                font=self.normal_font,
                bg=hour_frame.cget("bg"),
                fg="#64ffda" if self.theme_mode == "dark" else "#4a69bd"
            )
            temp_label.pack(pady=(5, 0))

            # Rain chance indicator
            if forecast['rain_chance'] > 0:
                rain_frame = tk.Frame(hour_frame, bg=hour_frame.cget("bg"))
                rain_frame.pack(pady=(5, 0))

                rain_icon = tk.Label(
                    rain_frame,
                    text="💧",
                    font=("Arial", 10),
                    bg=rain_frame.cget("bg"),
                    fg="#64b5f6"
                )
                rain_icon.pack(side=tk.LEFT, padx=(0, 3))

                rain_label = tk.Label(
                    rain_frame,
                    text=f"{forecast['rain_chance']:.0f}%",
                    font=self.small_font,
                    bg=rain_frame.cget("bg"),
                    fg="#64b5f6"
                )
                rain_label.pack(side=tk.LEFT)

            # Condition
            condition_label = tk.Label(
                hour_frame,
                text=forecast['condition'],
                font=self.small_font,
                bg=hour_frame.cget("bg"),
                fg="#c5cbe3" if self.theme_mode == "dark" else "#666666",
                wraplength=80
            )
            condition_label.pack(pady=(5, 0))

        # Update scroll region
        self.hourly_canvas.configure(scrollregion=self.hourly_canvas.bbox("all"))

    def update_clock(self, timezone=None):
        """Update clock display"""
        if timezone:
            current_time = datetime.now(timezone)
            time_str = current_time.strftime("%A, %B %d, %Y %H:%M:%S")
            self.datetime_label.config(text=time_str)
        self.root.after(1000, self.update_clock, timezone)

    def speak_weather(self):
        """Text-to-speech weather report"""
        if not self.weather_data:
            messagebox.showinfo("Audio", "No weather data available to read.")
            return

        city = self.weather_data['name']
        temp = self.weather_data['main']['temp']
        condition = self.weather_data['weather'][0]['description']
        feels_like = self.weather_data['main']['feels_like']
        humidity = self.weather_data['main']['humidity']
        wind_speed = self.weather_data['wind']['speed']

        unit_symbol = "Celsius" if self.unit_system == "metric" else "Fahrenheit"
        wind_unit = "kilometers per hour" if self.unit_system == "metric" else "miles per hour"

        text = f"Current weather in {city}: {temp:.1f} degrees {unit_symbol}, {condition}. "
        text += f"It feels like {feels_like:.1f} degrees. Humidity is {humidity} percent. "
        text += f"Wind speed is {wind_speed} {wind_unit}."

        def speak():
            try:
                engine = pyttsx3.init()

                # Set voice properties
                voices = engine.getProperty('voices')
                if voices:
                    engine.setProperty('voice', voices[0].id)

                engine.setProperty('rate', 150)
                engine.setProperty('volume', 0.9)

                engine.say(text)
                engine.runAndWait()
            except RuntimeError:
                try:
                    engine = pyttsx3.init()
                    engine.say(text)
                    engine.runAndWait()
                except Exception as e:
                    messagebox.showerror("Audio Error", f"Failed to read weather: {str(e)}")
            except Exception as e:
                messagebox.showerror("Audio Error", f"Failed to read weather: {str(e)}")

        threading.Thread(target=speak).start()


if __name__ == "__main__":
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()