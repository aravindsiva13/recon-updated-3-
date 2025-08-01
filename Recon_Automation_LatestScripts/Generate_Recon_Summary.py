# import mysql.connector
# import pandas as pd

# # MySQL connection details
# #host='localhost',  # e.g., localhost or an IP address
# #user='root',  # e.g., root
# #password='root',  # your MySQL password
# #database='reconciliation'  # the database you're using

# # Queries to extract data
# # queries = {
# #     'RECON_SUCCESS':'SELECT * FROM reconciliation.recon_summary where ((Cloud_Payment+Cloud_Refund) = (Paytm_Payment-Paytm_Refund+Phonepe_Payment-Phonepe_Refund+VMSMoney_Payment+VMSMoney_Refund+HDFC_Payment+HDFC_Refund+Card_Payment+Card_Refund+Sodexo_Payment+Sodexo_Refund+Cash_Payment)) ;',
# #     'RECON_INVESTIGATE': 'SELECT * FROM reconciliation.recon_summary where ((Cloud_Payment+Cloud_Refund) <> (Paytm_Payment-Paytm_Refund+Phonepe_Payment-Phonepe_Refund+VMSMoney_Payment+VMSMoney_Refund+HDFC_Payment+HDFC_Refund+Card_Payment+Card_Refund+Sodexo_Payment+Sodexo_Refund+Cash_Payment)) ;'
# # }


# queries = {
#     'RECON_SUCCESS': '''
#         SELECT * FROM reconciliation.recon_summary 
#         WHERE ABS(
#             (Cloud_Payment + Cloud_Refund + Cloud_MRefund) - 
#             (Paytm_Payment - Paytm_Refund + Phonepe_Payment - Phonepe_Refund + 
#              VMSMoney_Payment + VMSMoney_Refund + HDFC_Payment + HDFC_Refund + 
#              Card_Payment + Card_Refund + Sodexo_Payment + Sodexo_Refund + Cash_Payment)
#         ) < 0.01
#     ''',
#     'RECON_INVESTIGATE': '''
#         SELECT * FROM reconciliation.recon_summary 
#         WHERE ABS(
#             (Cloud_Payment + Cloud_Refund + Cloud_MRefund) - 
#             (Paytm_Payment - Paytm_Refund + Phonepe_Payment - Phonepe_Refund + 
#              VMSMoney_Payment + VMSMoney_Refund + HDFC_Payment + HDFC_Refund + 
#              Card_Payment + Card_Refund + Sodexo_Payment + Sodexo_Refund + Cash_Payment)
#         ) >= 0.01
#     '''
# }

# # Connect to MySQL
# conn = mysql.connector.connect(
# host='localhost',  # e.g., localhost or an IP address
# user='root',  # e.g., root
# password='root',  # your MySQL password
# database='reconciliation'  # the database you're using
# )

# # Create a Pandas ExcelWriter to write multiple sheets
# output_file = 'recon_summary.xlsx'
# with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
#     for sheet_name, query in queries.items():
#         # Execute the query
#         df = pd.read_sql(query, conn)
        
#         # Write the dataframe to an Excel sheet
#         df.to_excel(writer, sheet_name=sheet_name, index=False)

# # Close the MySQL connection
# conn.close()

# print(f"Data has been successfully written to {output_file}.")	




#2

import mysql.connector
import pandas as pd
import os
from config import create_connection, PATHS

# Queries to extract data
queries = {
    'RECON_SUCCESS': '''
        SELECT * FROM reconciliation.recon_summary 
        WHERE ABS(
            (Cloud_Payment + Cloud_Refund + Cloud_MRefund) - 
            (Paytm_Payment - Paytm_Refund + Phonepe_Payment - Phonepe_Refund + 
             VMSMoney_Payment + VMSMoney_Refund + HDFC_Payment + HDFC_Refund + 
             Card_Payment + Card_Refund + Sodexo_Payment + Sodexo_Refund + Cash_Payment)
        ) < 0.01
    ''',
    'RECON_INVESTIGATE': '''
        SELECT * FROM reconciliation.recon_summary 
        WHERE ABS(
            (Cloud_Payment + Cloud_Refund + Cloud_MRefund) - 
            (Paytm_Payment - Paytm_Refund + Phonepe_Payment - Phonepe_Refund + 
             VMSMoney_Payment + VMSMoney_Refund + HDFC_Payment + HDFC_Refund + 
             Card_Payment + Card_Refund + Sodexo_Payment + Sodexo_Refund + Cash_Payment)
        ) >= 0.01
    '''
}

# Connect to MySQL
conn = create_connection()

if conn:
    # Create a Pandas ExcelWriter to write multiple sheets
    output_file = os.path.join(PATHS['output_files'], 'recon_summary.xlsx')
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        for sheet_name, query in queries.items():
            # Execute the query
            df = pd.read_sql(query, conn)
            
            # Write the dataframe to an Excel sheet
            df.to_excel(writer, sheet_name=sheet_name, index=False)

    # Close the MySQL connection
    conn.close()

    print(f"Data has been successfully written to {output_file}.")
else:
    print("Failed to establish database connection.")