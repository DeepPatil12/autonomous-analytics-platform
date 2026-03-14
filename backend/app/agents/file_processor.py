"""
File Processing Agent
Responsible for detecting file type and extracting content from:
- CSV / Excel (structured data → pandas DataFrame)
- PDF / DOCX / TXT (unstructured text → string)
"""

import logging
import io
from pathlib import Path
from typing import Tuple, Optional, Any
import pandas as pd

logger = logging.getLogger(__name__)


class FileProcessingAgent:
    """
    Detects file type, parses content, and prepares data
    for downstream agents (DataAnalyst or RetrievalAgent).
    """

    def process(self, file_path: str, original_filename: str) -> Tuple[str, Any]:
        """
        Process a file and return (file_category, content).
        
        Returns:
            file_category: 'structured' | 'unstructured'
            content: pd.DataFrame for structured, str for unstructured
        """
        ext = Path(original_filename).suffix.lower()

        logger.info(f"FileProcessingAgent: Processing {original_filename} (ext={ext})")

        if ext == ".csv":
            return "structured", self._process_csv(file_path)
        elif ext in (".xlsx", ".xls"):
            return "structured", self._process_excel(file_path)
        elif ext == ".pdf":
            return "unstructured", self._process_pdf(file_path)
        elif ext == ".docx":
            return "unstructured", self._process_docx(file_path)
        elif ext == ".txt":
            return "unstructured", self._process_txt(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")

    # ─── Structured Data Processors ─────────────────────────────────────────

    def _process_csv(self, file_path: str) -> pd.DataFrame:
        """Load and clean a CSV file into a DataFrame."""
        try:
            # Try UTF-8 first, fall back to latin-1
            try:
                df = pd.read_csv(file_path, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding="latin-1")

            df = self._clean_dataframe(df)
            logger.info(f"CSV loaded: {df.shape[0]} rows × {df.shape[1]} columns")
            return df
        except Exception as e:
            logger.error(f"CSV processing error: {e}")
            raise

    def _process_excel(self, file_path: str) -> pd.DataFrame:
        """Load the first sheet of an Excel file into a DataFrame."""
        try:
            df = pd.read_excel(file_path, engine="openpyxl")
            df = self._clean_dataframe(df)
            logger.info(f"Excel loaded: {df.shape[0]} rows × {df.shape[1]} columns")
            return df
        except Exception as e:
            logger.error(f"Excel processing error: {e}")
            raise

    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Basic DataFrame cleaning:
        - Strip whitespace from column names
        - Parse date-like columns
        - Drop fully empty rows/columns
        """
        df.columns = [str(c).strip() for c in df.columns]
        df = df.dropna(how="all").dropna(axis=1, how="all")

        for col in df.columns:
            if df[col].dtype == object:
                # Try to infer numeric columns stored as strings
                try:
                    converted = pd.to_numeric(df[col].str.replace(",", "").str.strip(), errors="raise")
                    df[col] = converted
                except (ValueError, AttributeError):
                    pass

        # Attempt to parse likely date columns
        date_keywords = ["date", "time", "period", "month", "year"]
        for col in df.columns:
            if any(kw in col.lower() for kw in date_keywords) and df[col].dtype == object:
                try:
                    df[col] = pd.to_datetime(df[col], infer_datetime_format=True, errors="ignore")
                except Exception:
                    pass

        return df

    # ─── Unstructured Text Processors ────────────────────────────────────────

    def _process_pdf(self, file_path: str) -> str:
        """Extract text from a PDF file using PyPDF2."""
        try:
            import PyPDF2
            text_parts = []
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for i, page in enumerate(reader.pages):
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        text_parts.append(f"[Page {i+1}]\n{page_text}")

            full_text = "\n\n".join(text_parts)
            logger.info(f"PDF extracted: {len(full_text)} characters from {len(reader.pages)} pages")
            return full_text
        except Exception as e:
            logger.error(f"PDF processing error: {e}")
            raise

    def _process_docx(self, file_path: str) -> str:
        """Extract text from a DOCX file using python-docx."""
        try:
            from docx import Document
            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            full_text = "\n\n".join(paragraphs)
            logger.info(f"DOCX extracted: {len(full_text)} characters")
            return full_text
        except Exception as e:
            logger.error(f"DOCX processing error: {e}")
            raise

    def _process_txt(self, file_path: str) -> str:
        """Read a plain text file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
            logger.info(f"TXT read: {len(text)} characters")
            return text
        except Exception as e:
            logger.error(f"TXT processing error: {e}")
            raise

    def get_schema_info(self, df: pd.DataFrame) -> dict:
        """Return schema metadata for a DataFrame."""
        return {
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "shape": {"rows": df.shape[0], "columns": df.shape[1]},
            "numeric_columns": list(df.select_dtypes(include="number").columns),
            "categorical_columns": list(df.select_dtypes(include="object").columns),
            "datetime_columns": list(df.select_dtypes(include="datetime").columns),
        }
