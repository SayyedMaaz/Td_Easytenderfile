"""Module for saving data to JSON files in the bidsinfoglobal system."""

import os
import csv
import json
import threading
from collections import deque

import pandas as pd

from bidsinfoglobal import functions as fn, bigclass as bc, config


class DataSaver:
    """
    A class for saving data to JSON and CSV files in the bidsinfoglobal system.

    This class manages the storage of data in chunks, allowing for efficient
    saving to both CSV and JSON formats.

    Attributes:
        filename (str): The base filename for the output files, generated from the script name and the current date and time.
        csv_filepath (str): The file path for the CSV file.
        json_filepath (str): The file path for the JSON file.
        chunk_size (int): The number of records to store before writing to the CSV file.
        fields (list): The list of fields to be included in the CSV and JSON output.
        data_list (list): A list to temporarily store incoming data records.
    """
    def __init__(self, script_name, chunk_size=50, fields: list = config.TD_FIELDS):
        """
        Initialize the DataSaver object.

        Args:
            script_name (str): The name of the script, used to generate the output filenames.
            chunk_size (int): The number of records to save before writing to the CSV file (default is 50).
            fields (list): The fields to be included in the CSV and JSON output (default is config.TD_FIELDS).
        """
        self.filename = script_name + '_' + fn.get_dwt('%Y-%m-%d-%H-%M-%S')
        self.csv_filepath = config.TMP_DIR + '/' + self.filename + '.csv'
        self.json_filepath = config.TMP_DIR + '/' + self.filename + '.json'
        self.chunk_size = chunk_size
        self.fields = fields

        with open(self.csv_filepath, 'w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=self.fields)
            writer.writeheader()

        self.data_list = []

    def update(self, data):
        """
        Update the data list with a new record.

        This method appends a copy of the provided data to the internal list
        and triggers saving to CSV if the chunk size is reached.

        Args:
            data (dict): A dictionary representing a single record to be saved.
        """
        self.data_list.append(data.copy())

        if len(self.data_list) == self.chunk_size:
            self.save_to_csv()

    def save_to_json(self):
        """
        Save the collected data to a JSON file.

        This method converts the current CSV data to a JSON format, drops any
        duplicate records, and then saves the JSON data to the specified file.
        If the CSV file exists, it is deleted after saving the JSON data.
        """
        if self.data_list:
            self.save_to_csv()

        df = pd.read_csv(self.csv_filepath, dtype=str)
        df.drop_duplicates(inplace=True)
        json_data = df.replace({pd.NA: None, pd.NaT: None, float('nan'): None}).to_dict(orient='records')

        with open(self.json_filepath, 'w', encoding='utf-8') as file:
            json.dump(json_data, file, ensure_ascii=False, indent=4)

        if os.path.exists(self.csv_filepath):
            os.remove(self.csv_filepath)

    def save_to_csv(self):
        """
        Append the collected data to the CSV file.

        This method writes all records in the internal data list to the CSV file
        and then clears the list for future use.
        """
        with open(self.csv_filepath, 'a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=self.fields)
            writer.writerows(self.data_list)

        self.data_list.clear()
