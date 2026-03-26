import pandas as pd
import os
import re

def generate_fitment_html(df):
    """
    Generates the HTML for the fitment information section based on DataFrame rows.
    Groups by Year.
    """
    # Sort by Year descending, then Make, Model
    df = df.sort_values(by=['Year', 'Make', 'Model'], ascending=[False, True, True])
    
    html_parts = []
    
    for year, group in df.groupby('Year', sort=False):
        year_html = f'''
            <div class="dx-fitment-year">
              <h3 class="dx-fitment-year-title">{year}</h3>
              <table class="dx-fitment-table">
                <thead><tr><th>Make</th><th>Model</th><th>Notes</th></tr></thead>
                <tbody>'''
        
        for _, row in group.iterrows():
            make = str(row['Make']).upper()
            model = str(row['Model']).upper()
            notes = str(row['Specific']) if pd.notna(row['Specific']) else "All Models"
            
            # Simple formatting for notes
            notes_fmt = notes.replace(';', '; ').replace('**', '<strong>').replace('__', '<strong>')
            
            year_html += f'''
                  <tr><td class="make">{make}</td><td class="model">{model}</td><td class="notes dx-fitment-note">{notes_fmt}</td></tr>'''
        
        year_html += '''
                </tbody>
              </table>
            </div>'''
        html_parts.append(year_html)
    
    return "\n".join(html_parts)

def generate_recommendations_html(recs_list):
    """
    Generates the HTML for the "You Might Also Be Interested In" sidebar section.
    recs_list: list of dicts with 'link' and 'img' keys.
    """
    if not recs_list:
        return ""
    html_parts = ['<div class="dx-related">']
    for i, rec in enumerate(recs_list, 1):
        if rec.get('link') and rec.get('img'):
            html_parts.append(f'''
              <a class="dx-thumb-wrap" href="{rec['link']}" id="rec{i}-link">
                <img class="dx-thumb" src="{rec['img']}" id="rec{i}-img" alt="Related Item">
              </a>''')
    html_parts.append('        </div>')
    
    return "\n".join(html_parts)

def fill_template(template_str, df, recommendations=None):
    """
    Fills the template with data from DataFrame and optional recommendations list.
    """
    fitment_html = generate_fitment_html(df)
    recs_html = generate_recommendations_html(recommendations)

    template = template_str

    # Replace Fitment
    start_tag = '<div class="dx-fitment-accordion">'
    fitment_start_idx = template.find(start_tag)
    if fitment_start_idx != -1:
        next_section_idx = template.find('<!-- STEPS -->')
        if next_section_idx == -1:
             next_section_idx = template.find('<section class="dx-steps">')
        
        fitment_end_idx = template.rfind('</div>', fitment_start_idx, next_section_idx)
        
        if fitment_end_idx != -1:
            template = template[:fitment_start_idx + len(start_tag)] + "\n" + fitment_html + "\n        " + template[fitment_end_idx:]

    # Replace Recommendations
    if recs_html:
        rec_title = 'You Might Also Be Interested In</h2>'
        rec_start_idx = template.find(rec_title)
        if rec_start_idx != -1:
            related_start_tag = '<div class="dx-related">'
            related_start_marker = template.find(related_start_tag, rec_start_idx)
            if related_start_marker != -1:
                related_end_marker = template.find('</div>', related_start_marker + len(related_start_tag))
                if related_end_marker != -1:
                    template = template[:related_start_marker] + recs_html + template[related_end_marker + 6:]

    return template

if __name__ == "__main__":
    # Maintain CLI functionality for backward compatibility
    import sys
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    EXCEL_PATH = os.path.join(BASE_DIR, 'Book 5.xlsx')
    TEMPLATE_PATH = os.path.join(BASE_DIR, 'eBay Souce Code (USE).txt')
    OUTPUT_PATH = os.path.join(BASE_DIR, 'eBay_Listing_Filled.html')
    
    if os.path.exists(EXCEL_PATH) and os.path.exists(TEMPLATE_PATH):
        df = pd.read_excel(EXCEL_PATH)
        with open(TEMPLATE_PATH, 'r', encoding='utf-8') as f:
            template = f.read()
        
        # Try to extract recs from df if they exist
        recs = []
        for i in range(1, 5):
            l, im = f'Rec{i}_Link', f'Rec{i}_Img'
            if l in df.columns and im in df.columns:
                links = df[l].dropna()
                imgs = df[im].dropna()
                if not links.empty and not imgs.empty:
                    recs.append({'link': links.iloc[0], 'img': imgs.iloc[0]})
        
        filled = fill_template(template, df, recs if recs else None)
        with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
            f.write(filled)
        print(f"Generated {OUTPUT_PATH}")
    else:
        print("Default files not found. Use as module.")
