import csv
from reportlab.platypus import SimpleDocTemplate,Paragraph
from reportlab.lib.styles import getSampleStyleSheet
S=getSampleStyleSheet()
def pdf(path,title,sections):
    st=[Paragraph(title,S['Title']),Paragraph("Fictional document for demo use only.",S['Italic'])]
    for h,items in sections:
        st.append(Paragraph(h,S['Heading2']))
        st+=[Paragraph(t,S['BodyText']) for t in items]
    SimpleDocTemplate(path,title=title).build(st)
H='hr_demo/docs/'
pdf(H+'leave_policy.pdf','BlueWave Shipping - Leave Policy (Shore Staff)',[
('1. Scope',['This policy applies to all shore-based employees. It does not apply to seafarers.']),
('2. Annual Leave',['Employees get 24 days of paid annual leave per calendar year, earned at 2 days per month.','Up to 8 unused days may be carried forward and must be used by 31 March.','Leave of more than 5 consecutive days must be requested 15 days in advance.']),
('3. Sick Leave',['Employees get 12 days of paid sick leave per year. A medical certificate is required for absence of more than 2 consecutive days.','Unused sick leave is not carried forward.']),
('4. Parental Leave',['Maternity leave is 26 weeks. Paternity leave is 10 working days, to be taken within 6 months of the birth.']),
('5. Probation',['Employees on probation (first 6 months) earn annual leave but may take at most 3 days during probation.'])])
pdf(H+'travel_policy.pdf','BlueWave Shipping - Business Travel Policy',[
('1. Approval',['All business travel must be approved by the line manager at least 7 days before departure. International travel also needs department head approval.']),
('2. Air Travel',['Economy class is standard. Business class is allowed only for flights longer than 8 hours.']),
('3. Hotel and Meals',['Hotel limit is INR 5,000 per night for domestic travel and USD 150 per night for international travel.','Meal allowance is INR 1,200 per day domestic and USD 50 per day international.']),
('4. Claims',['Expense claims with receipts must be submitted within 10 working days of return. Late claims need Finance Manager approval.']),
('5. Travel and Leave',['Personal leave may be added to a business trip if approved. It is counted as annual leave and the employee pays the extra costs.'])])
pdf(H+'code_of_conduct.pdf','BlueWave Shipping - Code of Conduct',[
('1. Working Hours',['Office hours are 09:00 to 18:00, Monday to Friday. Remote work is allowed up to 2 days per week with manager approval. Employees on probation may not work remotely.']),
('2. Gifts',['Gifts from vendors worth more than INR 2,000 must be declined. Smaller gifts must be recorded in the gift register. Cash is never accepted.']),
('3. Confidentiality',['Company and vessel data must not be shared outside the company or uploaded to public tools.']),
('4. Reporting',['Report misconduct to HR or the ethics mailbox ethics@bluewave.example. Retaliation against a reporter is prohibited.'])])
D='spares_demo/docs/'
rows=[('BW-1001','Fuel injector nozzle','Main engine','Nordic Marine Spares',185,42,10),
('BW-1002','Piston ring set','Main engine','Nordic Marine Spares',640,6,8),
('BW-1003','Exhaust valve spindle','Main engine','Nordic Marine Spares',1250,3,4),
('BW-1004','Cylinder head gasket','Aux engine','Nordic Marine Spares',95,30,12),
('BW-2001','Centrifugal pump impeller','Pumps','Harbor Pump Co',310,14,5),
('BW-2002','Mechanical seal 45mm','Pumps','Harbor Pump Co',78,0,10),
('BW-2003','Pump shaft sleeve','Pumps','Harbor Pump Co',120,9,6),
('BW-2004','Bearing kit 6310','Pumps','Harbor Pump Co',66,25,10),
('BW-3001','Oil filter element','Filters','Nordic Marine Spares',22,120,50),
('BW-3002','Fuel filter element','Filters','Nordic Marine Spares',28,35,50)]
with open(D+'catalogue.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['part_no','description','category','supplier','unit_price_usd','stock_qty','reorder_level']);w.writerows(rows)
pdf(D+'nordic_supplier_terms.pdf','Nordic Marine Spares - Supply Terms',[
('1. Lead Time',['Standard lead time is 14 days. Exhaust valve spindles take 35 days.']),
('2. Orders',['Minimum order value is USD 500. Orders above USD 5,000 get a 5% discount.']),
('3. Shipping',['Free delivery to Mumbai port for orders above USD 2,000. Otherwise a flat fee of USD 120 applies.']),
('4. Warranty and Returns',['Parts carry a 12 month warranty from delivery. Unused parts may be returned within 30 days with a 10% restocking fee.'])])
pdf(D+'harbor_pump_terms.pdf','Harbor Pump Co - Supply Terms',[
('1. Lead Time',['Standard lead time is 10 days. Urgent orders ship in 4 days with a 20% surcharge.']),
('2. Orders',['Minimum order value is USD 250. Orders of 20 or more units of one part get an 8% discount.']),
('3. Shipping',['Delivery is charged at a flat USD 90 per order.']),
('4. Warranty and Returns',['Warranty is 6 months from delivery. Mechanical seals cannot be returned once the packaging is opened.'])])
open('hr_demo/brief.txt','w').write("I need an assistant that answers HR policy questions for shore staff about leave, business travel and conduct. It should be polite and short, name the source document, and say so when the documents do not cover a question.\n")
open('spares_demo/brief.txt','w').write("I need an assistant for our procurement team to look up ship spare parts, check stock against reorder levels, work out order costs, and explain supplier lead times, discounts, shipping and warranty.\n")
open('synthesis_prompt.txt','w').write("""Prompt that describes these fictional demo documents (written with Claude's help):

Create fictional demo data for a shipping company.
1. HR: three short policy PDFs (leave, business travel, code of conduct) with exact numbers, limits and exceptions. Include some questions that need two documents. Do not cover salary.
2. Ship spares: a 10-row catalogue CSV (part number, description, category, supplier, price, stock, reorder level) and two supplier terms PDFs with different lead times, discounts, shipping and warranty.
3. A one-paragraph brief for each assistant.
""")
