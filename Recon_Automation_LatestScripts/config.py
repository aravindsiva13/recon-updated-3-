# import mysql.connector
# from mysql.connector import Error
# import os

# # Database Configuration
# DB_CONFIG = {
#     'host': 'localhost',
#     'user': 'root',
#     'password': 'root',
#     'database': 'reconciliation'
# }

# # File Paths Configuration - Dynamic relative paths
# import os

# # Get the directory where this config file is located
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# PATHS = {
#     'base_directory': BASE_DIR,
#     'output_files': os.path.join(BASE_DIR, 'Output_Files'),
#     'input_files': os.path.join(BASE_DIR, 'Input_Files'),
# }

# # Database Connection Function
# def create_connection():
#     """
#     Establish a MySQL connection using centralized configuration
#     """
#     try:
#         connection = mysql.connector.connect(**DB_CONFIG)
#         if connection.is_connected():
#             print("Connection to MySQL is successful!")
#             return connection
#     except Error as e:
#         print(f"Error: {e}")
#         return None




import mysql.connector
from mysql.connector import Error
import os

# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'reconciliation'
}

# Get the directory where this config file is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# File Paths Configuration - Dynamic relative paths
PATHS = {
    'base_directory': BASE_DIR,
    'output_files': os.path.join(BASE_DIR, 'Output_Files'),
    'input_files': os.path.join(BASE_DIR, 'Input_Files'),
}

# Database Connection Function
def create_connection():
    """
    Establish a MySQL connection using centralized configuration
    """
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if connection.is_connected():
            print("Connection to MySQL is successful!")
            return connection
    except Error as e:
        print(f"Error: {e}")
        return None