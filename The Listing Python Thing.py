import pandas as pd
import os
import re

# File paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_PATH = os.path.join(BASE_DIR, 'Book 5.xlsx')
TEMPLATE_PATH = os.path.join(BASE_DIR, 'eBay Souce Code (USE).txt')
OUTPUT_PATH = os.path.join(BASE_DIR, 'eBay_Listing_Filled.html')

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
            
            # Simple formatting for notes if it contains semi-colons or bold text
            notes_fmt = notes.replace(';', '; ').replace('**', '<strong>').replace('__', '<strong>')
            
            year_html += f'''
                  <tr><td class="make">{make}</td><td class="model">{model}</td><td class="notes dx-fitment-note">{notes_fmt}</td></tr>'''
        
        year_html += '''
                </tbody>
              </table>
            </div>'''
        html_parts.append(year_html)
    
    return "\n".join(html_parts)

def generate_recommendations_html(df):
    """
    Generates the HTML for the "You Might Also Be Interested In" sidebar section.
    Looks for RecX_Link and RecX_Img columns.
    """
    recommendations = []
    
    # Try to find columns for up to 4 recommendations
    for i in range(1, 5):
        link_col = f'Rec{i}_Link'
        img_col = f'Rec{i}_Img'
        
        if link_col in df.columns and img_col in df.columns:
            # Use the first non-null value for these (since they are likely the same across rows)
            links = df[link_col].dropna()
            imgs = df[img_col].dropna()
            
            if not links.empty and not imgs.empty:
                recommendations.append({
                    'link': links.iloc[0],
                    'img': imgs.iloc[0]
                })

    if not recommendations:
        # Return default HTML if no recommendations found in Excel
        # This keeps the original structure if the user hasn't added these columns yet
        return None

    html_parts = ['<div class="dx-related">']
    for rec in recommendations:
        html_parts.append(f'''
          <a class="dx-thumb-wrap" href="{rec['link']}">
            <img class="dx-thumb" src="{rec['img']}" alt="Related Item">
          </a>''')
    html_parts.append('        </div>')
    
    return "\n".join(html_parts)

def main():
    print("Reading Excel file...")
    try:
        df = pd.read_excel(EXCEL_PATH)
    except Exception as e:
        print(f"Error reading Excel: {e}")
        return

    print("Reading HTML template...")
    try:
        with open(TEMPLATE_PATH, 'r', encoding='utf-8') as f:
            template = f.read()
    except Exception as e:
        print(f"Error reading template: {e}")
        return

    # Generate Fitment HTML
    print("Generating Fitment section...")
    fitment_html = generate_fitment_html(df)
    
    # Generate Recommendations HTML
    print("Generating Recommendations section...")
    recs_html = generate_recommendations_html(df)

    # Use Regex to replace the sections
    # Replace the entire dx-fitment-accordion content
    fitment_pattern = re.compile(r'<div class="dx-fitment-accordion">.*?</div>\s*<!--', re.DOTALL)
    # The template has </div> followed by <!-- STEPS --> or some other comment.
    # Searching for the container:
    
    # Let's be more precise with markers if possible, or just replace the inner content.
    # The template has:
    # <div class="dx-fitment-accordion">
    #   ... many <div class="dx-fitment-year"> ...
    # </div>
    
    start_tag = '<div class="dx-fitment-accordion">'
    end_marker = '</div>' # The FIRST </div> after the start_tag
    
    fitment_start_idx = template.find(start_tag)
    if fitment_start_idx != -1:
        # Find the closing </div> of the accordion
        # We need to find the matching </div> or just the one before the next section
        # Since the fitment-year divs also have </div>, we need to find the one after all years.
        # A safer way is to find the next section's start: <!-- STEPS -->
        next_section_idx = template.find('<!-- STEPS -->')
        if next_section_idx == -1:
             next_section_idx = template.find('<section class="dx-steps">')
        
        # The closing </div> of the accordion should be just before that
        fitment_end_idx = template.rfind('</div>', fitment_start_idx, next_section_idx)
        
        if fitment_end_idx != -1:
            template = template[:fitment_start_idx + len(start_tag)] + "\n" + fitment_html + "\n        " + template[fitment_end_idx:]
            print("Fitment section replaced.")
    else:
        print("Warning: Fitment accordion section not found in template.")

    # Replace Recommendations section
    if recs_html:
        rec_title = 'You Might Also Be Interested In</h2>'
        rec_start_idx = template.find(rec_title)
        if rec_start_idx != -1:
            # Find the <div class="dx-related">...</div>
            related_start_tag = '<div class="dx-related">'
            related_start_marker = template.find(related_start_tag, rec_start_idx)
            if related_start_marker != -1:
                # Find the closing </div> of dx-related
                related_end_marker = template.find('</div>', related_start_marker + len(related_start_tag))
                if related_end_marker != -1:
                    template = template[:related_start_marker] + recs_html + template[related_end_marker + 6:]
                    print("Recommendations section replaced.")
    else:
        print("No recommendations found in Excel, skipping replacement.")

    # Save final HTML
    print(f"Saving filled template to {OUTPUT_PATH}...")
    try:
        with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
            f.write(template)
        print("Done!")
    except Exception as e:
        print(f"Error saving output: {e}")

if __name__ == "__main__":
    main()
