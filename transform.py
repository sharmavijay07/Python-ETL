import pandas as pd
import logging
from registry import get_client_config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', filename='etl_process.log')
logger = logging.getLogger(__name__)

def generate_missing_value_rules(client_config):
    missing_value_rules = {}
    for col in client_config.get("string_columns", []):
        missing_value_rules[col] = "Unknown"
    for col in client_config.get("float_columns", []):
        missing_value_rules[col] = 0
    for col in client_config.get("date_columns", []):
        missing_value_rules[col] = "drop"
    return missing_value_rules

def handle_missing_values(df, missing_value_rules):
    logger.info("Handling missing values")
    missing_values = df.isnull().sum()
    logger.info("Missing values per column:\n%s", missing_values)
    for col, fill_value in missing_value_rules.items():
        if col in df.columns:
            if fill_value == "drop":
                df = df.dropna(subset=[col])
            else:
                df[col] = df[col].replace("", fill_value).fillna(fill_value)
    logger.info("Missing values handled. New shape: %s", df.shape)
    return df

def remove_duplicates(df, unique_key):
    logger.info("Checking for duplicate transactions based on %s", unique_key)
    initial_rows = df.shape[0]
    df = df.drop_duplicates(subset=[unique_key], keep="first")
    logger.info("Removed %d duplicate rows. New shape: %s", initial_rows - df.shape[0], df.shape)
    return df

def standardize_dates(df, date_columns):
    logger.info("Standardizing date formats for columns: %s", date_columns)
    def parse_date(date_str):
        if not isinstance(date_str, str):
            return pd.NaT
        for fmt in ["%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"]:
            try:
                return pd.to_datetime(date_str, format=fmt)
            except ValueError:
                continue
        logger.warning("Unparseable date: %s", date_str)
        return pd.NaT
    for col in date_columns:
        if col in df.columns:
            df[col] = df[col].apply(parse_date)
            df = df.dropna(subset=[col])
            df[col] = df[col].dt.strftime("%Y-%m-%d")
    logger.info("Date formats standardized to YYYY-MM-DD")
    return df

def convert_numeric_columns(df, numeric_columns):
    logger.info("Converting numeric columns: %s", numeric_columns)
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    logger.info("Numeric columns converted")
    return df

def clean_string_columns(df, string_columns):
    logger.info("Cleaning string columns: %s", string_columns)
    for col in string_columns:
        if col in df.columns:
            df[col] = df[col].str.strip().str.title()
    logger.info("String columns cleaned")
    return df

def transform_main(df, client_config):
    logger.info("Starting data transformation")
    
    # Step 1: Generate and apply missing value rules
    missing_value_rules = generate_missing_value_rules(client_config)
    df = handle_missing_values(df, missing_value_rules)
    
    # Step 2: Remove duplicates
    unique_key = client_config.get("unique_key", "transaction_id")
    df = remove_duplicates(df, unique_key)
    
    # Step 3: Standardize dates
    date_columns = client_config.get("date_columns", [])
    df = standardize_dates(df, date_columns)
    
    # Step 4: Convert numeric columns
    numeric_columns = client_config.get("float_columns", [])
    df = convert_numeric_columns(df, numeric_columns)
    
    # Step 5: Clean string columns
    string_columns = client_config.get("string_columns", [])
    df = clean_string_columns(df, string_columns)
    
    logger.info("Data transformation completed. Final shape: %s", df.shape)
    return df

# Example usage
client_config = {
    "string_columns": ["product_category"],
    "float_columns": ["sales_amount", "quantity"],
    "date_columns": ["sale_date"],
    "unique_key": "transaction_id"
}
df = pd.DataFrame({
    'transaction_id': ['TXN001', 'TXN002', 'TXN003', 'TXN004', 'TXN001'],
    'sales_amount': [1500.0, None, 1800.0, 2200.0, 1500.0],
    'quantity': [50, 40, None, 30, 50],
    'product_category': ['Antibiotics  ', ' painkillers', 'Vaccines', '  antifungals ', 'Antibiotics'],
    'sale_date': ['2023-01-15', '15/01/2023', '2023-01-15', '2023/01/15', '2023-01-15']
})
df = transform_main(df, client_config)
print(df)
    