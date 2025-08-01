#!/usr/bin/env python3
"""
Database vs Frontend Data Verification Script
===========================================

This script compares data between database and frontend exports to ensure consistency.
Supports MySQL/PostgreSQL databases and CSV/JSON file formats.

Requirements:
- pip install pandas pymysql psycopg2-binary openpyxl sqlalchemy

Usage:
    python data_verification.py
"""

import pandas as pd
import pymysql
import psycopg2
import json
import sys
import os
from typing import Dict, List, Tuple, Optional, Union
from datetime import datetime
import numpy as np
from sqlalchemy import create_engine
import warnings

# Suppress pandas warnings about DBAPI2
warnings.filterwarnings('ignore', category=UserWarning, module='pandas')


class DatabaseConfig:
    """Database configuration class"""
    def __init__(self, db_type: str, host: str, port: int, database: str, 
                 username: str, password: str):
        self.db_type = db_type.lower()
        self.host = host
        self.port = port
        self.database = database
        self.username = username
        self.password = password


class DataVerifier:
    """Main class for data verification between database and frontend"""
    
    def __init__(self, db_config: DatabaseConfig):
        self.db_config = db_config
        self.connection = None
        self.engine = None
        
    def connect_to_database(self) -> bool:
        """Establish database connection using SQLAlchemy"""
        try:
            from urllib.parse import quote_plus
            from sqlalchemy import text
            
            # URL encode the password to handle special characters
            encoded_password = quote_plus(self.db_config.password)
            
            if self.db_config.db_type == 'mysql':
                connection_string = (
                    f"mysql+pymysql://{self.db_config.username}:"
                    f"{encoded_password}@{self.db_config.host}:"
                    f"{self.db_config.port}/{self.db_config.database}"
                )
            elif self.db_config.db_type == 'postgresql':
                connection_string = (
                    f"postgresql+psycopg2://{self.db_config.username}:"
                    f"{encoded_password}@{self.db_config.host}:"
                    f"{self.db_config.port}/{self.db_config.database}"
                )
            else:
                raise ValueError(f"Unsupported database type: {self.db_config.db_type}")
            
            print(f"🔗 Connecting to: {self.db_config.db_type}://{self.db_config.username}@{self.db_config.host}:{self.db_config.port}/{self.db_config.database}")
            
            self.engine = create_engine(connection_string, echo=False)
            
            # Test connection with proper SQLAlchemy 2.0 syntax
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1 as test"))
                test_row = result.fetchone()
                if test_row is None or test_row[0] != 1:
                    raise Exception("Connection test failed")
                
            print(f"✅ Successfully connected to {self.db_config.db_type.upper()} database")
            return True
            
        except Exception as e:
            print(f"❌ Database connection failed: {str(e)}")
            print(f"🔍 Connection details:")
            print(f"   Host: {self.db_config.host}")
            print(f"   Port: {self.db_config.port}")
            print(f"   Database: {self.db_config.database}")
            print(f"   Username: {self.db_config.username}")
            print(f"   Password: {'*' * len(self.db_config.password)}")
            
            # Additional debugging
            print(f"\n🔧 Troubleshooting tips:")
            print(f"   1. Check if MySQL is running: netstat -an | findstr 3306")
            print(f"   2. Test connection: mysql -u {self.db_config.username} -p -h {self.db_config.host}")
            print(f"   3. Verify database exists: SHOW DATABASES;")
            print(f"   4. Check user permissions: SHOW GRANTS FOR '{self.db_config.username}'@'{self.db_config.host}';")
            
            return False
    
    def fetch_database_data(self, table_name: str, query: Optional[str] = None) -> pd.DataFrame:
        """Fetch data from database"""
        try:
            from sqlalchemy import text
            
            if query is None:
                query = f"SELECT * FROM {table_name}"
            
            print(f"🔄 Executing query: {query}")
            
            # Use text() wrapper for SQLAlchemy 2.0 compatibility
            df = pd.read_sql_query(text(query), self.engine)
            
            print(f"✅ Fetched {len(df)} rows from database")
            return df
            
        except Exception as e:
            print(f"❌ Failed to fetch database data: {str(e)}")
            return pd.DataFrame()
    
    def load_frontend_data(self, file_path: str) -> pd.DataFrame:
        """Load data from CSV or JSON file with better error handling"""
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                print(f"❌ File not found: {file_path}")
                print(f"📁 Current directory: {os.getcwd()}")
                print(f"📂 Files in current directory:")
                for f in os.listdir('.'):
                    if f.endswith(('.csv', '.json', '.xlsx', '.xls')):
                        print(f"   - {f}")
                return pd.DataFrame()
            
            file_extension = os.path.splitext(file_path)[1].lower()
            
            if file_extension == '.csv':
                df = pd.read_csv(file_path)
                print(f"✅ Loaded CSV file with {len(df)} rows")
                
            elif file_extension == '.json':
                df = pd.read_json(file_path)
                print(f"✅ Loaded JSON file with {len(df)} rows")
                
            elif file_extension in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
                print(f"✅ Loaded Excel file with {len(df)} rows")
                
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
            
            return df
            
        except Exception as e:
            print(f"❌ Failed to load frontend data: {str(e)}")
            return pd.DataFrame()
    
    def create_sample_export(self, db_data: pd.DataFrame, output_file: str = "sample_export.csv"):
        """Create a sample export file from database data for testing"""
        try:
            # Take first 100 rows as sample
            sample_data = db_data.head(100).copy()
            
            # Add some intentional differences for testing
            if len(sample_data) > 10:
                # Modify some values to create test differences
                sample_data.iloc[5, 1] = "MODIFIED_VALUE"  # Modify second column of 6th row
                if 'Cloud_Payment' in sample_data.columns:
                    sample_data.loc[sample_data.index[10], 'Cloud_Payment'] = 999.99
            
            sample_data.to_csv(output_file, index=False)
            print(f"✅ Created sample export file: {output_file}")
            print(f"   Contains {len(sample_data)} rows with some test modifications")
            return True
            
        except Exception as e:
            print(f"❌ Failed to create sample export: {str(e)}")
            return False
    
    def normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names for comparison"""
        df_normalized = df.copy()
        
        # Convert column names to lowercase and replace spaces/special chars with underscores
        df_normalized.columns = (df_normalized.columns
                               .str.lower()
                               .str.replace(' ', '_')
                               .str.replace('-', '_')
                               .str.replace('.', '_')
                               .str.strip())
        
        return df_normalized
    
    def normalize_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize data types for comparison"""
        df_normalized = df.copy()
        
        for col in df_normalized.columns:
            # Handle numeric columns
            if df_normalized[col].dtype in ['object']:
                # Try to convert to numeric
                numeric_series = pd.to_numeric(df_normalized[col], errors='ignore')
                if not numeric_series.equals(df_normalized[col]):
                    df_normalized[col] = numeric_series
            
            # Handle datetime columns
            if df_normalized[col].dtype == 'object':
                try:
                    df_normalized[col] = pd.to_datetime(df_normalized[col], errors='ignore')
                except:
                    pass
            
            # Convert NaN to None for consistent comparison
            df_normalized[col] = df_normalized[col].where(pd.notnull(df_normalized[col]), None)
        
        return df_normalized
    
    def find_unique_identifier(self, df1: pd.DataFrame, df2: pd.DataFrame) -> Optional[str]:
        """Find a suitable unique identifier column"""
        common_columns = set(df1.columns) & set(df2.columns)
        
        # Priority list of potential ID columns
        id_candidates = ['id', 'txn_refno', 'transaction_id', 'ref_no', 'reference_number']
        
        for candidate in id_candidates:
            if candidate in common_columns:
                if (df1[candidate].nunique() == len(df1) and 
                    df2[candidate].nunique() == len(df2)):
                    return candidate
        
        # If no obvious ID column, check all common columns
        for col in common_columns:
            if (df1[col].nunique() == len(df1) and 
                df2[col].nunique() == len(df2)):
                return col
        
        return None
    
    def compare_datasets(self, db_data: pd.DataFrame, frontend_data: pd.DataFrame, 
                        id_column: Optional[str] = None) -> Dict:
        """Compare two datasets and return detailed results"""
        
        # Normalize both datasets
        db_normalized = self.normalize_data_types(self.normalize_column_names(db_data))
        frontend_normalized = self.normalize_data_types(self.normalize_column_names(frontend_data))
        
        print(f"📊 Database data shape: {db_normalized.shape}")
        print(f"📊 Frontend data shape: {frontend_normalized.shape}")
        
        results = {
            'is_identical': False,
            'row_count_match': False,
            'column_count_match': False,
            'column_names_match': False,
            'data_matches': False,
            'differences': [],
            'missing_columns': {'db': [], 'frontend': []},
            'missing_rows': {'db': [], 'frontend': []},
            'value_differences': []
        }
        
        # Check row counts
        results['row_count_match'] = len(db_normalized) == len(frontend_normalized)
        
        # Check column counts and names
        db_columns = set(db_normalized.columns)
        frontend_columns = set(frontend_normalized.columns)
        
        results['column_count_match'] = len(db_columns) == len(frontend_columns)
        results['column_names_match'] = db_columns == frontend_columns
        
        # Find missing columns
        results['missing_columns']['frontend'] = list(db_columns - frontend_columns)
        results['missing_columns']['db'] = list(frontend_columns - db_columns)
        
        # Get common columns for comparison
        common_columns = list(db_columns & frontend_columns)
        
        if not common_columns:
            results['differences'].append("No common columns found between datasets")
            return results
        
        # Find or determine unique identifier
        if id_column is None:
            id_column = self.find_unique_identifier(db_normalized, frontend_normalized)
        
        if id_column and id_column in common_columns:
            # Sort by ID column
            db_sorted = db_normalized.sort_values(id_column).reset_index(drop=True)
            frontend_sorted = frontend_normalized.sort_values(id_column).reset_index(drop=True)
            
            # Check for missing rows
            db_ids = set(db_sorted[id_column])
            frontend_ids = set(frontend_sorted[id_column])
            
            results['missing_rows']['frontend'] = list(db_ids - frontend_ids)
            results['missing_rows']['db'] = list(frontend_ids - db_ids)
            
            # Compare common rows
            common_ids = db_ids & frontend_ids
            db_common = db_sorted[db_sorted[id_column].isin(common_ids)].set_index(id_column)
            frontend_common = frontend_sorted[frontend_sorted[id_column].isin(common_ids)].set_index(id_column)
            
        else:
            print("⚠️  No unique identifier found, comparing by row position")
            db_sorted = db_normalized.reset_index(drop=True)
            frontend_sorted = frontend_normalized.reset_index(drop=True)
            
            # Take minimum number of rows for comparison
            min_rows = min(len(db_sorted), len(frontend_sorted))
            db_common = db_sorted.iloc[:min_rows]
            frontend_common = frontend_sorted.iloc[:min_rows]
            id_column = 'row_index'
        
        # Compare values column by column
        for col in common_columns:
            if col == id_column:
                continue
                
            if col not in db_common.columns or col not in frontend_common.columns:
                continue
            
            db_col = db_common[col]
            frontend_col = frontend_common[col]
            
            # Handle different data types
            try:
                if db_col.dtype != frontend_col.dtype:
                    # Try to convert to same type
                    if pd.api.types.is_numeric_dtype(db_col) or pd.api.types.is_numeric_dtype(frontend_col):
                        db_col = pd.to_numeric(db_col, errors='coerce')
                        frontend_col = pd.to_numeric(frontend_col, errors='coerce')
                
                # Compare values
                mask = ~(db_col.equals(frontend_col) | (pd.isna(db_col) & pd.isna(frontend_col)))
                
                if isinstance(mask, bool):
                    if mask:
                        differences = [(db_col, frontend_col)]
                    else:
                        differences = []
                else:
                    if mask.any():
                        if id_column == 'row_index':
                            differences = [(i, db_col.iloc[i], frontend_col.iloc[i]) 
                                         for i in range(len(mask)) if mask.iloc[i]]
                        else:
                            differences = [(idx, db_col.loc[idx], frontend_col.loc[idx]) 
                                         for idx in mask[mask].index]
                    else:
                        differences = []
                
                if differences:
                    results['value_differences'].append({
                        'column': col,
                        'differences': differences[:10]  # Limit to first 10 differences
                    })
                    
            except Exception as e:
                results['differences'].append(f"Error comparing column {col}: {str(e)}")
        
        # Determine if data matches
        results['data_matches'] = (
            results['row_count_match'] and 
            results['column_names_match'] and 
            len(results['value_differences']) == 0 and
            len(results['missing_rows']['db']) == 0 and
            len(results['missing_rows']['frontend']) == 0
        )
        
        results['is_identical'] = results['data_matches']
        
        return results
    
    def print_comparison_results(self, results: Dict):
        """Print detailed comparison results"""
        print("\n" + "="*60)
        print("🔍 DATA VERIFICATION RESULTS")
        print("="*60)
        
        if results['is_identical']:
            print("✅ PERFECT MATCH: Database and frontend data are identical!")
        else:
            print("❌ MISMATCH DETECTED: Differences found between datasets")
        
        print(f"\n📊 SUMMARY:")
        print(f"   Row count match: {'✅' if results['row_count_match'] else '❌'}")
        print(f"   Column count match: {'✅' if results['column_count_match'] else '❌'}")
        print(f"   Column names match: {'✅' if results['column_names_match'] else '❌'}")
        print(f"   Data values match: {'✅' if results['data_matches'] else '❌'}")
        
        # Missing columns
        if results['missing_columns']['db'] or results['missing_columns']['frontend']:
            print(f"\n📋 MISSING COLUMNS:")
            if results['missing_columns']['frontend']:
                print(f"   In Frontend (not in DB): {results['missing_columns']['frontend']}")
            if results['missing_columns']['db']:
                print(f"   In Database (not in Frontend): {results['missing_columns']['db']}")
        
        # Missing rows
        if results['missing_rows']['db'] or results['missing_rows']['frontend']:
            print(f"\n📄 MISSING ROWS:")
            if results['missing_rows']['frontend']:
                print(f"   In Frontend (not in DB): {len(results['missing_rows']['frontend'])} rows")
                if len(results['missing_rows']['frontend']) <= 10:
                    print(f"      IDs: {results['missing_rows']['frontend']}")
            if results['missing_rows']['db']:
                print(f"   In Database (not in Frontend): {len(results['missing_rows']['db'])} rows")
                if len(results['missing_rows']['db']) <= 10:
                    print(f"      IDs: {results['missing_rows']['db']}")
        
        # Value differences
        if results['value_differences']:
            print(f"\n💥 VALUE DIFFERENCES ({len(results['value_differences'])} columns):")
            for diff in results['value_differences'][:5]:  # Show first 5 columns with differences
                print(f"\n   Column: {diff['column']}")
                for i, (id_val, db_val, frontend_val) in enumerate(diff['differences'][:3]):  # Show first 3 differences
                    print(f"      Row {id_val}: DB='{db_val}' vs Frontend='{frontend_val}'")
                if len(diff['differences']) > 3:
                    print(f"      ... and {len(diff['differences']) - 3} more differences")
        
        # General differences
        if results['differences']:
            print(f"\n⚠️  OTHER ISSUES:")
            for diff in results['differences']:
                print(f"   - {diff}")
    
    def close_connection(self):
        """Close database connection"""
        if self.engine:
            self.engine.dispose()
            print("🔌 Database connection closed")


def get_user_input():
    """Get file path from user with suggestions"""
    print("\n📁 FILE SELECTION:")
    print("=" * 30)
    
    # List available files in current directory
    current_files = []
    for f in os.listdir('.'):
        if f.endswith(('.csv', '.json', '.xlsx', '.xls')):
            current_files.append(f)
    
    if current_files:
        print("📂 Available files in current directory:")
        for i, f in enumerate(current_files, 1):
            print(f"   {i}. {f}")
        print(f"   {len(current_files) + 1}. Enter custom path")
        print(f"   {len(current_files) + 2}. Create sample export for testing")
        
        try:
            choice = input(f"\nSelect file (1-{len(current_files) + 2}): ").strip()
            
            if choice.isdigit():
                choice_num = int(choice)
                if 1 <= choice_num <= len(current_files):
                    return current_files[choice_num - 1], False
                elif choice_num == len(current_files) + 1:
                    custom_path = input("Enter file path: ").strip()
                    return custom_path, False
                elif choice_num == len(current_files) + 2:
                    return None, True  # Signal to create sample
            
            # If invalid choice, ask for custom path
            custom_path = input("Enter file path: ").strip()
            return custom_path, False
            
        except KeyboardInterrupt:
            print("\n❌ Cancelled by user")
            return None, False
    else:
        print("❌ No CSV/JSON/Excel files found in current directory")
        choice = input("1. Enter custom path\n2. Create sample export\nChoice (1-2): ").strip()
        
        if choice == "2":
            return None, True
        else:
            custom_path = input("Enter file path: ").strip()
            return custom_path, False


def main():
    """Main function to run the verification"""
    
    # Configuration
    print("🚀 Database vs Frontend Data Verification Tool")
    print("=" * 50)
    
    # Database configuration
    db_config = DatabaseConfig(
        db_type='mysql',  # or 'postgresql'
        host='localhost',
        port=3306,  # 5432 for PostgreSQL
        database='reconciliation',
        username='root',
        password='root'
    )
    
    table_name = 'payment_refund'  # Your table name
    
    # Optional: Custom query instead of SELECT *
    custom_query = None  # f"SELECT * FROM {table_name} WHERE date >= '2024-01-01'"
    
    # Initialize verifier
    verifier = DataVerifier(db_config)
    
    try:
        # Connect to database
        if not verifier.connect_to_database():
            return
        
        # Fetch database data
        print(f"\n🔄 Fetching data from table: {table_name}")
        db_data = verifier.fetch_database_data(table_name, custom_query)
        
        if db_data.empty:
            print("❌ No data found in database")
            return
        
        # Get frontend file path from user
        frontend_file_path, create_sample = get_user_input()
        
        if create_sample:
            # Create sample export for testing
            sample_file = "sample_export.csv"
            if verifier.create_sample_export(db_data, sample_file):
                frontend_file_path = sample_file
            else:
                return
        
        if not frontend_file_path:
            print("❌ No file selected")
            return
        
        # Load frontend data
        print(f"\n📁 Loading frontend data from: {frontend_file_path}")
        frontend_data = verifier.load_frontend_data(frontend_file_path)
        
        if frontend_data.empty:
            print("❌ No data found in frontend file")
            return
        
        # Compare datasets
        print(f"\n🔍 Comparing datasets...")
        results = verifier.compare_datasets(db_data, frontend_data)
        
        # Print results
        verifier.print_comparison_results(results)
        
        # Save detailed report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"verification_report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            # Convert non-serializable objects to strings
            serializable_results = {
                k: (v if isinstance(v, (str, int, float, bool, list, dict)) 
                    else str(v)) for k, v in results.items()
            }
            json.dump(serializable_results, f, indent=2, default=str)
        
        print(f"\n📄 Detailed report saved to: {report_file}")
        
    except Exception as e:
        print(f"❌ Verification failed: {str(e)}")
        
    finally:
        verifier.close_connection()


if __name__ == "__main__":
    main()