from PIL import Image, ImageDraw, ImageFont
from datetime import datetime, timedelta
import calendar
import io
from typing import List, Dict

class CalendarRenderer:
    def __init__(self):
        # Dark theme colors
        self.bg_color = (30, 30, 30)
        self.text_color = (255, 255, 255)
        self.grid_color = (60, 60, 60)
        self.header_bg = (45, 45, 45)
        self.event_bg = (88, 101, 242) # Discord Blurple
        self.event_text = (255, 255, 255)
        
        # Dimensions
        self.width = 1200
        self.height = 800
        self.margin = 20
        self.header_height = 60
        self.day_header_height = 40
        
        # Grid calculation
        self.cols = 7
        self.rows = 6 # Max weeks in a month
        
        self.cell_width = (self.width - 2 * self.margin) / self.cols
        self.cell_height = (self.height - 2 * self.margin - self.header_height - self.day_header_height) / self.rows

    def _get_color_for_user(self, username: str) -> tuple:
        """Generates a consistent color based on the username."""
        import hashlib
        hash_object = hashlib.md5(username.encode())
        hex_dig = hash_object.hexdigest()
        
        # Take first 6 chars for RGB
        r = int(hex_dig[0:2], 16)
        g = int(hex_dig[2:4], 16)
        b = int(hex_dig[4:6], 16)
        
        # Ensure color is not too dark (since we have dark bg)
        # Simple approach: ensure at least one component is bright or average is high
        if (r + g + b) / 3 < 80:
            r = min(255, r + 100)
            g = min(255, g + 100)
            b = min(255, b + 100)
            
        return (r, g, b)

    def generate_month_image(self, year: int, month: int, events: List[Dict]) -> io.BytesIO:
        img = Image.new('RGB', (self.width, self.height), self.bg_color)
        draw = ImageDraw.Draw(img)
        
        # Load fonts (using default if custom not available, but trying to be nice)
        try:
            # Try to load a nice font if available on system, otherwise default
            title_font = ImageFont.truetype("Arial.ttf", 36)
            day_font = ImageFont.truetype("Arial.ttf", 20)
            event_font = ImageFont.truetype("Arial.ttf", 12)
            date_font = ImageFont.truetype("Arial.ttf", 16)
        except IOError:
            title_font = ImageFont.load_default()
            day_font = ImageFont.load_default()
            event_font = ImageFont.load_default()
            date_font = ImageFont.load_default()

        # Draw Title (Month Year)
        # French Month Names
        french_months = {
            1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
            7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"
        }
        month_name = french_months.get(month, calendar.month_name[month])
        title_text = f"{month_name} {year}"
        # Use textbbox to get dimensions
        bbox = draw.textbbox((0, 0), title_text, font=title_font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        
        draw.text(
            (self.width // 2 - text_w // 2, self.margin + (self.header_height - text_h) // 2),
            title_text,
            font=title_font,
            fill=self.text_color
        )

        # Draw Day Headers (Mon, Tue, ...)
        days = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
        y_start = self.margin + self.header_height
        
        for i, day in enumerate(days):
            x = self.margin + i * self.cell_width
            # Center text in cell
            bbox = draw.textbbox((0, 0), day, font=day_font)
            text_w = bbox[2] - bbox[0]
            draw.text(
                (x + (self.cell_width - text_w) // 2, y_start + 10),
                day,
                font=day_font,
                fill=self.text_color
            )

        # Draw Grid and Dates
        cal = calendar.Calendar(firstweekday=0) # 0 = Monday
        month_days = cal.monthdayscalendar(year, month)
        
        grid_y_start = y_start + self.day_header_height
        
        for r, week in enumerate(month_days):
            for c, day in enumerate(week):
                x = self.margin + c * self.cell_width
                y = grid_y_start + r * self.cell_height
                
                # Draw cell border
                draw.rectangle(
                    [x, y, x + self.cell_width, y + self.cell_height],
                    outline=self.grid_color,
                    width=1
                )
                
                if day != 0:
                    # Draw date number
                    draw.text(
                        (x + 5, y + 5),
                        str(day),
                        font=date_font,
                        fill=self.text_color
                    )
                    
                    # Draw events for this day
                    day_events = [
                        e for e in events 
                        if datetime.fromisoformat(e['start']).day == day
                    ]
                    
                    event_y = y + 25
                    for event in day_events[:3]: # Limit to 3 events per cell to fit
                        # Format: HH:MM User
                        start_dt = datetime.fromisoformat(event['start'])
                        time_str = start_dt.strftime("%H:%M")
                        event_text = f"{time_str} {event['username']}"
                        
                        # Get user color
                        user_color = self._get_color_for_user(event['username'])
                        
                        # Draw event background
                        draw.rectangle(
                            [x + 2, event_y, x + self.cell_width - 2, event_y + 16],
                            fill=user_color
                        )
                        
                        # Determine text color based on brightness (simple check)
                        brightness = (user_color[0] * 299 + user_color[1] * 587 + user_color[2] * 114) / 1000
                        text_fill = (0, 0, 0) if brightness > 128 else (255, 255, 255)
                        
                        draw.text(
                            (x + 4, event_y + 1),
                            event_text,
                            font=event_font,
                            fill=text_fill
                        )
                        event_y += 18
                    
                    if len(day_events) > 3:
                         draw.text(
                            (x + 4, event_y + 1),
                            f"+ {len(day_events) - 3} autres",
                            font=event_font,
                            fill=(150, 150, 150)
                        )

        # Save to buffer
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return buf

    def generate_day_image(self, date: datetime.date, events: List[Dict]) -> io.BytesIO:
        # Custom dimensions for day view
        width = 800
        # Dynamic height based on events, minimum 400
        item_height = 100
        header_height = 80
        height = max(400, header_height + len(events) * item_height + self.margin * 2)
        
        img = Image.new('RGB', (width, height), self.bg_color)
        draw = ImageDraw.Draw(img)
        
        try:
            title_font = ImageFont.truetype("Arial.ttf", 40)
            item_title_font = ImageFont.truetype("Arial.ttf", 24)
            item_detail_font = ImageFont.truetype("Arial.ttf", 18)
        except IOError:
            title_font = ImageFont.load_default()
            item_title_font = ImageFont.load_default()
            item_detail_font = ImageFont.load_default()

        # Draw Title
        # French Date Format
        french_days = {
            0: "Lundi", 1: "Mardi", 2: "Mercredi", 3: "Jeudi", 4: "Vendredi", 5: "Samedi", 6: "Dimanche"
        }
        french_months = {
            1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
            7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"
        }
        
        day_name = french_days[date.weekday()]
        month_name = french_months[date.month]
        date_str = f"{day_name} {date.day} {month_name} {date.year}"
        
        draw.text((self.margin, self.margin), f"Programme du {date_str}", font=title_font, fill=self.text_color)
        
        y = self.margin + header_height
        
        if not events:
            draw.text((self.margin, y), "Aucun événement prévu pour aujourd'hui.", font=item_title_font, fill=(150, 150, 150))
        
        for event in events:
            # Get user color
            user_color = self._get_color_for_user(event['username'])
            
            # Draw event block background
            draw.rectangle(
                [self.margin, y, width - self.margin, y + item_height - 10],
                fill=self.header_bg,
                outline=self.grid_color,
                width=1
            )
            
            # Draw colored accent bar
            draw.rectangle(
                [self.margin, y, self.margin + 10, y + item_height - 10],
                fill=user_color
            )
            
            start_dt = datetime.fromisoformat(event['start'])
            end_dt = datetime.fromisoformat(event['end'])
            time_str = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
            
            # Draw Details
            # Title
            draw.text((self.margin + 25, y + 10), event['title'], font=item_title_font, fill=self.text_color)
            
            # Username
            draw.text((self.margin + 25, y + 45), f"@{event['username']}", font=item_detail_font, fill=(200, 200, 200))
            
            # Time (Right aligned)
            bbox = draw.textbbox((0, 0), time_str, font=item_title_font)
            text_w = bbox[2] - bbox[0]
            draw.text((width - self.margin - text_w - 20, y + 35), time_str, font=item_title_font, fill=self.text_color)
            
            y += item_height

        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return buf
