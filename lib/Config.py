import json

class Config:

    def __init__(self):
        config_path = "config.json"
        with open(config_path, "r") as config_file:
            config_json_object = json.load(config_file)

            self.main_data_file = config_json_object["mainDataFile"]
            self.main_db_file = config_json_object.get("mainDbFile", "./data/uctenky.db")
            self.backup_folder = config_json_object["backupFolder"]
            self.export_folder = config_json_object["exportFolder"]
            self.pdf_template_location = config_json_object["pdfTemplateLocation"]
            self.pdf_output_folder_single_docs = config_json_object["pdfOutputFolderSingleDocs"]
            self.pdf_output_folder_weekly_bundles = config_json_object["pdfOutputFolderWeeklyBundles"]
            self.archive_pdf_path = config_json_object["archivePdfPath"] 
            self.export_password_hash = config_json_object["exportPasswordHash"] 

    def get(self, key, default=None):
        """Get a configuration value by key, returning default if not found."""
        return getattr(self, key, default)