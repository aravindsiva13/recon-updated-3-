#!/usr/bin/env python3
"""
Refund Data Analysis Script
==========================
Fetches and analyzes refund data from the reconciliation database with detailed calculations.
Shows perfect matches, mismatches, and refund-related entries with verification logic.
"""

import mysql.connector
import pandas as pd
from datetime import datetime
import sys
from typing import Dict, List, Tuple, Any
from decimal import Decimal, ROUND_HALF_UP
import json

class RefundAnalyzer:
    def __init__(self, db_config: Dict[str, str]):
        """Initialize the RefundAnalyzer with database configuration."""
        self.db_config = db_config
        self.connection = None
        self.tolerance = Decimal('0.01')  # 1 cent tolerance for matching
        
    def connect_database(self) -> bool:
        """Establish database connection."""
        try:
            self.connection = mysql.connector.connect(**self.db_config)
            print("✅ Database connection established successfully")
            return True
        except mysql.connector.Error as err:
            print(f"❌ Database connection failed: {err}")
            return False
    
    def close_connection(self):
        """Close database connection."""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("🔒 Database connection closed")
    
    def safe_decimal(self, value: Any) -> Decimal:
        """Safely convert value to Decimal with proper handling of None and invalid values."""
        if value is None:
            return Decimal('0.00')
        try:
            return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except (ValueError, TypeError, decimal.InvalidOperation):
            return Decimal('0.00')
    
    def calculate_cloud_net(self, row: Dict[str, Any]) -> Decimal:
        """
        Calculate Cloud Net Amount using corrected logic for negative refunds.
        Cloud Net = Cloud_Payment - |Cloud_Refund| - |Cloud_MRefund|
        """
        cloud_payment = self.safe_decimal(row.get('Cloud_Payment', 0))
        cloud_refund_raw = self.safe_decimal(row.get('Cloud_Refund', 0))
        cloud_mrefund_raw = self.safe_decimal(row.get('Cloud_MRefund', 0))
        
        # Handle negative refunds (convert to positive amounts for subtraction)
        cloud_refund = abs(cloud_refund_raw)
        cloud_mrefund = abs(cloud_mrefund_raw)
        
        cloud_net = cloud_payment - cloud_refund - cloud_mrefund
        return cloud_net
    
    def calculate_gateway_net(self, row: Dict[str, Any]) -> Decimal:
        """
        Calculate Gateway Net Amount.
        Gateway Net = Sum(All_Payments) - Sum(All_Refunds)
        """
        # Payment gateways
        payments = (
            self.safe_decimal(row.get('Paytm_Payment', 0)) +
            self.safe_decimal(row.get('Phonepe_Payment', 0)) +
            self.safe_decimal(row.get('VMSMoney_Payment', 0)) +
            self.safe_decimal(row.get('Card_Payment', 0)) +
            self.safe_decimal(row.get('Sodexo_Payment', 0)) +
            self.safe_decimal(row.get('HDFC_Payment', 0)) +
            self.safe_decimal(row.get('CASH_Payment', 0))
        )
        
        # Refund gateways
        refunds = (
            self.safe_decimal(row.get('Paytm_Refund', 0)) +
            self.safe_decimal(row.get('Phonepe_Refund', 0)) +
            self.safe_decimal(row.get('VMSMoney_Refund', 0)) +
            self.safe_decimal(row.get('Card_Refund', 0)) +
            self.safe_decimal(row.get('Sodexo_Refund', 0)) +
            self.safe_decimal(row.get('HDFC_Refund', 0))
        )
        
        gateway_net = payments - refunds
        return gateway_net
    
    def determine_status(self, cloud_net: Decimal, gateway_net: Decimal) -> Tuple[str, Decimal]:
        """
        Determine the reconciliation status and difference amount.
        Returns: (status, difference_amount)
        """
        difference = abs(cloud_net - gateway_net)
        
        if difference <= self.tolerance:
            return "PERFECT_MATCH", difference
        elif difference > Decimal('10.00'):
            return "MAJOR_MISMATCH", difference
        else:
            return "MINOR_MISMATCH", difference
    
    def categorize_transaction(self, row: Dict[str, Any]) -> str:
        """Categorize transaction based on refund presence."""
        cloud_refund = abs(self.safe_decimal(row.get('Cloud_Refund', 0)))
        cloud_mrefund = abs(self.safe_decimal(row.get('Cloud_MRefund', 0)))
        
        # Check gateway refunds
        gateway_refunds = (
            self.safe_decimal(row.get('Paytm_Refund', 0)) +
            self.safe_decimal(row.get('Phonepe_Refund', 0)) +
            self.safe_decimal(row.get('VMSMoney_Refund', 0)) +
            self.safe_decimal(row.get('Card_Refund', 0)) +
            self.safe_decimal(row.get('Sodexo_Refund', 0)) +
            self.safe_decimal(row.get('HDFC_Refund', 0))
        )
        
        if cloud_mrefund > 0:
            return "MANUAL_REFUND"
        elif cloud_refund > 0 or gateway_refunds > 0:
            return "REFUND_TRANSACTION"
        else:
            return "PAYMENT_ONLY"
    
    def fetch_refund_data(self) -> pd.DataFrame:
        """Fetch all reconciliation data from the database."""
        query = """
        SELECT 
            Txn_Source,
            Txn_Type,
            Txn_RefNo,
            Txn_Machine,
            Txn_MID,
            Txn_Date,
            Cloud_Payment,
            Cloud_Refund,
            Cloud_MRefund,
            Paytm_Payment,
            Paytm_Refund,
            Phonepe_Payment,
            Phonepe_Refund,
            VMSMoney_Payment,
            VMSMoney_Refund,
            Card_Payment,
            Card_Refund,
            Sodexo_Payment,
            Sodexo_Refund,
            HDFC_Payment,
            HDFC_Refund,
            CASH_Payment
        FROM reconciliation.Recon_Summary
        ORDER BY Txn_Date DESC, Txn_RefNo ASC
        """
        
        try:
            df = pd.read_sql(query, self.connection)
            print(f"✅ Fetched {len(df)} records from Recon_Summary table")
            return df
        except mysql.connector.Error as err:
            print(f"❌ Error fetching data: {err}")
            return pd.DataFrame()
    
    def analyze_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Perform detailed analysis on the fetched data."""
        if df.empty:
            return {"error": "No data to analyze"}
        
        analysis_results = {
            "total_records": len(df),
            "analysis_timestamp": datetime.now().isoformat(),
            "records": [],
            "summary": {
                "by_status": {},
                "by_category": {},
                "by_gateway": {},
                "totals": {}
            }
        }
        
        # Counters for verification
        status_counts = {"PERFECT_MATCH": 0, "MINOR_MISMATCH": 0, "MAJOR_MISMATCH": 0}
        category_counts = {"PAYMENT_ONLY": 0, "REFUND_TRANSACTION": 0, "MANUAL_REFUND": 0}
        total_cloud_net = Decimal('0.00')
        total_gateway_net = Decimal('0.00')
        total_differences = Decimal('0.00')
        
        # Process each record
        for index, row in df.iterrows():
            # Calculate amounts using corrected logic
            cloud_net = self.calculate_cloud_net(row)
            gateway_net = self.calculate_gateway_net(row)
            status, difference = self.determine_status(cloud_net, gateway_net)
            category = self.categorize_transaction(row)
            
            # Create detailed record
            record_detail = {
                "row_number": index + 1,
                "txn_refno": str(row.get('Txn_RefNo', '')),
                "txn_date": str(row.get('Txn_Date', '')),
                "txn_machine": str(row.get('Txn_Machine', '')),
                "txn_mid": str(row.get('Txn_MID', '')),
                "cloud_calculations": {
                    "cloud_payment": float(self.safe_decimal(row.get('Cloud_Payment', 0))),
                    "cloud_refund_raw": float(self.safe_decimal(row.get('Cloud_Refund', 0))),
                    "cloud_refund_abs": float(abs(self.safe_decimal(row.get('Cloud_Refund', 0)))),
                    "cloud_mrefund_raw": float(self.safe_decimal(row.get('Cloud_MRefund', 0))),
                    "cloud_mrefund_abs": float(abs(self.safe_decimal(row.get('Cloud_MRefund', 0)))),
                    "cloud_net": float(cloud_net)
                },
                "gateway_calculations": {
                    "total_payments": float(
                        self.safe_decimal(row.get('Paytm_Payment', 0)) +
                        self.safe_decimal(row.get('Phonepe_Payment', 0)) +
                        self.safe_decimal(row.get('VMSMoney_Payment', 0)) +
                        self.safe_decimal(row.get('Card_Payment', 0)) +
                        self.safe_decimal(row.get('Sodexo_Payment', 0)) +
                        self.safe_decimal(row.get('HDFC_Payment', 0)) +
                        self.safe_decimal(row.get('CASH_Payment', 0))
                    ),
                    "total_refunds": float(
                        self.safe_decimal(row.get('Paytm_Refund', 0)) +
                        self.safe_decimal(row.get('Phonepe_Refund', 0)) +
                        self.safe_decimal(row.get('VMSMoney_Refund', 0)) +
                        self.safe_decimal(row.get('Card_Refund', 0)) +
                        self.safe_decimal(row.get('Sodexo_Refund', 0)) +
                        self.safe_decimal(row.get('HDFC_Refund', 0))
                    ),
                    "gateway_net": float(gateway_net)
                },
                "reconciliation": {
                    "status": status,
                    "difference": float(difference),
                    "category": category,
                    "is_perfect_match": status == "PERFECT_MATCH",
                    "has_refunds": category != "PAYMENT_ONLY"
                }
            }
            
            analysis_results["records"].append(record_detail)
            
            # Update counters
            status_counts[status] += 1
            category_counts[category] += 1
            total_cloud_net += cloud_net
            total_gateway_net += gateway_net
            total_differences += difference
        
        # Compile summary statistics
        analysis_results["summary"] = {
            "by_status": {
                "perfect_matches": status_counts["PERFECT_MATCH"],
                "minor_mismatches": status_counts["MINOR_MISMATCH"],
                "major_mismatches": status_counts["MAJOR_MISMATCH"],
                "total_mismatches": status_counts["MINOR_MISMATCH"] + status_counts["MAJOR_MISMATCH"],
                "match_percentage": round((status_counts["PERFECT_MATCH"] / len(df)) * 100, 2)
            },
            "by_category": {
                "payment_only": category_counts["PAYMENT_ONLY"],
                "refund_transactions": category_counts["REFUND_TRANSACTION"],
                "manual_refunds": category_counts["MANUAL_REFUND"],
                "refund_percentage": round(((category_counts["REFUND_TRANSACTION"] + category_counts["MANUAL_REFUND"]) / len(df)) * 100, 2)
            },
            "totals": {
                "total_cloud_net": float(total_cloud_net),
                "total_gateway_net": float(total_gateway_net),
                "total_system_difference": float(total_cloud_net - total_gateway_net),
                "total_absolute_differences": float(total_differences),
                "average_difference": float(total_differences / len(df))
            },
            "validation": {
                "records_processed": len(df),
                "records_analyzed": len(analysis_results["records"]),
                "status_sum_check": sum(status_counts.values()) == len(df),
                "category_sum_check": sum(category_counts.values()) == len(df)
            }
        }
        
        return analysis_results
    
    def print_detailed_report(self, analysis: Dict[str, Any]):
        """Print a detailed, well-structured report."""
        if "error" in analysis:
            print(f"❌ Analysis Error: {analysis['error']}")
            return
        
        print("\n" + "="*80)
        print("🔍 REFUND DATA ANALYSIS REPORT")
        print("="*80)
        print(f"📅 Analysis Timestamp: {analysis['analysis_timestamp']}")
        print(f"📊 Total Records Processed: {analysis['total_records']:,}")
        
        summary = analysis["summary"]
        
        # Status Summary
        print("\n📈 RECONCILIATION STATUS SUMMARY")
        print("-" * 50)
        print(f"✅ Perfect Matches:     {summary['by_status']['perfect_matches']:,} ({summary['by_status']['match_percentage']:.2f}%)")
        print(f"⚠️  Minor Mismatches:   {summary['by_status']['minor_mismatches']:,}")
        print(f"🚨 Major Mismatches:    {summary['by_status']['major_mismatches']:,}")
        print(f"❌ Total Mismatches:    {summary['by_status']['total_mismatches']:,}")
        
        # Category Summary
        print("\n💰 TRANSACTION CATEGORY SUMMARY")
        print("-" * 50)
        print(f"💵 Payment Only:        {summary['by_category']['payment_only']:,}")
        print(f"🔄 Refund Transactions: {summary['by_category']['refund_transactions']:,}")
        print(f"🔧 Manual Refunds:      {summary['by_category']['manual_refunds']:,}")
        print(f"📊 Refund Percentage:   {summary['by_category']['refund_percentage']:.2f}%")
        
        # Financial Summary
        print("\n💸 FINANCIAL SUMMARY")
        print("-" * 50)
        print(f"🏦 Total Cloud Net:     ₹{summary['totals']['total_cloud_net']:,.2f}")
        print(f"🏪 Total Gateway Net:   ₹{summary['totals']['total_gateway_net']:,.2f}")
        print(f"⚖️  System Difference:   ₹{summary['totals']['total_system_difference']:,.2f}")
        print(f"📏 Avg Difference:      ₹{summary['totals']['average_difference']:,.2f}")
        
        # Validation Summary
        print("\n✅ VALIDATION CHECKS")
        print("-" * 50)
        validation = summary["validation"]
        print(f"Records Processed: {validation['records_processed']:,}")
        print(f"Records Analyzed:  {validation['records_analyzed']:,}")
        print(f"Status Sum Check:  {'✅ PASS' if validation['status_sum_check'] else '❌ FAIL'}")
        print(f"Category Sum Check: {'✅ PASS' if validation['category_sum_check'] else '❌ FAIL'}")
    
    def print_sample_records(self, analysis: Dict[str, Any], sample_size: int = 5):
        """Print sample records for each category."""
        if "error" in analysis:
            return
        
        records = analysis["records"]
        
        # Group records by status and category
        perfect_matches = [r for r in records if r["reconciliation"]["status"] == "PERFECT_MATCH"]
        mismatches = [r for r in records if r["reconciliation"]["status"] != "PERFECT_MATCH"]
        refund_records = [r for r in records if r["reconciliation"]["has_refunds"]]
        
        print("\n" + "="*80)
        print("📋 SAMPLE RECORDS ANALYSIS")
        print("="*80)
        
        # Perfect Matches Sample
        if perfect_matches:
            print(f"\n✅ PERFECT MATCHES (Sample {min(sample_size, len(perfect_matches))} of {len(perfect_matches)})")
            print("-" * 70)
            for i, record in enumerate(perfect_matches[:sample_size]):
                self._print_record_detail(record, i + 1)
        
        # Mismatches Sample
        if mismatches:
            print(f"\n❌ MISMATCHES (Sample {min(sample_size, len(mismatches))} of {len(mismatches)})")
            print("-" * 70)
            for i, record in enumerate(mismatches[:sample_size]):
                self._print_record_detail(record, i + 1)
        
        # Refund Records Sample
        if refund_records:
            print(f"\n🔄 REFUND TRANSACTIONS (Sample {min(sample_size, len(refund_records))} of {len(refund_records)})")
            print("-" * 70)
            for i, record in enumerate(refund_records[:sample_size]):
                self._print_record_detail(record, i + 1)
    
    def _print_record_detail(self, record: Dict[str, Any], sample_num: int):
        """Print detailed information for a single record."""
        print(f"\n🔸 Sample {sample_num}: {record['txn_refno']} | {record['reconciliation']['status']} | {record['reconciliation']['category']}")
        
        cloud = record["cloud_calculations"]
        gateway = record["gateway_calculations"]
        recon = record["reconciliation"]
        
        print(f"  📅 Date: {record['txn_date']} | Machine: {record['txn_machine']}")
        print(f"  🏦 Cloud:   Payment=₹{cloud['cloud_payment']:,.2f}, Refund=₹{cloud['cloud_refund_raw']:,.2f}, MRefund=₹{cloud['cloud_mrefund_raw']:,.2f} → Net=₹{cloud['cloud_net']:,.2f}")
        print(f"  🏪 Gateway: Payments=₹{gateway['total_payments']:,.2f}, Refunds=₹{gateway['total_refunds']:,.2f} → Net=₹{gateway['gateway_net']:,.2f}")
        print(f"  ⚖️  Result:  Difference=₹{recon['difference']:,.2f} | Status={recon['status']} | Category={recon['category']}")
    
    def export_to_files(self, analysis: Dict[str, Any], base_filename: str = "refund_analysis"):
        """Export analysis results to JSON and CSV files."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Export full analysis to JSON
        json_filename = f"{base_filename}_{timestamp}.json"
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
        print(f"📄 Full analysis exported to: {json_filename}")
        
        # Export records summary to CSV
        if "records" in analysis:
            records_data = []
            for record in analysis["records"]:
                flat_record = {
                    "Txn_RefNo": record["txn_refno"],
                    "Txn_Date": record["txn_date"],
                    "Txn_Machine": record["txn_machine"],
                    "Cloud_Net": record["cloud_calculations"]["cloud_net"],
                    "Gateway_Net": record["gateway_calculations"]["gateway_net"],
                    "Difference": record["reconciliation"]["difference"],
                    "Status": record["reconciliation"]["status"],
                    "Category": record["reconciliation"]["category"],
                    "Has_Refunds": record["reconciliation"]["has_refunds"]
                }
                records_data.append(flat_record)
            
            csv_filename = f"{base_filename}_summary_{timestamp}.csv"
            pd.DataFrame(records_data).to_csv(csv_filename, index=False)
            print(f"📊 Summary CSV exported to: {csv_filename}")

def main():
    """Main execution function."""
    # Database configuration
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': 'root',
        'database': 'reconciliation'
    }
    
    print("🚀 Starting Refund Data Analysis...")
    
    # Initialize analyzer
    analyzer = RefundAnalyzer(db_config)
    
    try:
        # Connect to database
        if not analyzer.connect_database():
            sys.exit(1)
        
        # Fetch data
        print("\n📥 Fetching data from database...")
        df = analyzer.fetch_refund_data()
        
        if df.empty:
            print("❌ No data found in database")
            sys.exit(1)
        
        # Perform analysis
        print("\n🔍 Analyzing data...")
        analysis_results = analyzer.analyze_data(df)
        
        # Print detailed report
        analyzer.print_detailed_report(analysis_results)
        
        # Print sample records
        analyzer.print_sample_records(analysis_results, sample_size=3)
        
        # Export results
        print(f"\n💾 Exporting results...")
        analyzer.export_to_files(analysis_results)
        
        print("\n🎉 Analysis completed successfully!")
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    finally:
        analyzer.close_connection()

if __name__ == "__main__":
    main()