
import sys
import logging
import configparser
import pandas as pd
import json
import os
from typing import Dict, Any, Optional

# 設置 logging 配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)


class UnityJsonParser:
    # 定義欄位索引常數
    COL_WAVE_NAME = 0
    COL_WAVE_ID = 1
    COL_INFO_ID = 2
    COL_FISH_TYPE = 3
    COL_PROBABILITY = 4
    COL_PATH_INDEX = 6
    COL_START_TIME = 7
    COL_LIFETIME = 8
    COL_SPEED_CURVE = 9
    COL_FIXED_UPDATE_COUNT = 10
    COL_WAVE_TIME = 11

    @staticmethod
    def resource_path(relative_path):
        """取得資源檔案的正確路徑，支援開發環境和打包後的 exe"""
        try:
            # PyInstaller 建立的臨時資料夾
            base_path = sys._MEIPASS
        except Exception:
            # 開發環境
            base_path = os.path.abspath(".")

        return os.path.join(base_path, relative_path)

    def __init__(self, config_path: str = 'Config.ini', output_dir: str = 'res'):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info("UnityJsonParser initialized")
        self.config = configparser.ConfigParser()
        self.config_path = self.resource_path(config_path)
        self.output_dir = output_dir
        self._load_config()
        self._ensure_output_dir()

    def _ensure_output_dir(self) -> None:
        """確保輸出目錄存在"""
        try:
            if not os.path.exists(self.output_dir):
                os.makedirs(self.output_dir)
                self.logger.info(f"建立輸出目錄: {self.output_dir}")
        except Exception as e:
            self.logger.error(f"建立輸出目錄失敗: {e}")
            raise

    def _load_config(self) -> None:
        """載入配置檔案"""
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"配置檔案不存在: {self.config_path}")

            self.config.read(self.config_path, encoding="utf-8")

            if 'Config' not in self.config:
                raise ValueError("配置檔案中缺少 [Config] 區段")

            required_keys = ['ExcelFilePath', 'ExcelSheetName']
            for key in required_keys:
                if key not in self.config['Config']:
                    raise ValueError(f"配置檔案中缺少必要參數: {key}")

        except Exception as e:
            self.logger.error(f"載入配置檔案失敗: {e}")
            raise

    def read_excel(self) -> pd.DataFrame:
        """讀取 Excel 檔案"""
        try:
            excel_path = self.config['Config']['ExcelFilePath']
            sheet_name = self.config['Config']['ExcelSheetName']

            # 智慧路徑檢測：先檢查外部檔案，再檢查內建檔案
            possible_paths = [
                # 1. exe 檔案所在目錄（外部檔案）
                os.path.join(os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else __file__),
                             os.path.basename(excel_path)),
                # 2. 當前工作目錄
                excel_path,
                # 3. PyInstaller 內建資源（如果有的話）
                self.resource_path(excel_path)
            ]

            full_excel_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    full_excel_path = path
                    break

            if not full_excel_path:
                raise FileNotFoundError(f"Excel 檔案不存在，已檢查路徑: {possible_paths}")

            self.logger.info(f"Reading Excel file: {full_excel_path}")

            # 沒有明確表頭，用 index 讀取
            df = pd.read_excel(full_excel_path, header=None,
                               sheet_name=sheet_name)

            if df.empty:
                raise ValueError("Excel 檔案為空")

            self.logger.info(f"成功讀取 Excel，共 {len(df)} 行資料")
            return df

        except Exception as e:
            self.logger.error(f"讀取 Excel 檔案失敗: {e}")
            raise

    def _is_valid_cell_value(self, value: Any, check_digit: bool = False) -> bool:
        """檢查儲存格值是否有效"""
        if pd.isna(value):
            return False

        str_value = str(value).strip()
        if str_value == "":
            return False

        if check_digit and not str_value.isdigit():
            return False

        return True

    def _safe_int_convert(self, value: Any, default: Optional[int] = None) -> Optional[int]:
        """安全的整數轉換"""
        try:
            if pd.isna(value):
                return default
            return int(value)
        except (ValueError, TypeError):
            self.logger.warning(f"無法轉換為整數: {value}，使用預設值: {default}")
            return default

    def _process_wave_info(self, row: pd.Series, current_wave: str, results: Dict[str, Any]) -> None:
        """處理 Wave 資訊"""
        if current_wave not in results:
            results[current_wave] = {
                "WaveID": self._safe_int_convert(row[self.COL_WAVE_ID]),
                "FixedUpdateCountPerSecond": self._safe_int_convert(row[self.COL_FIXED_UPDATE_COUNT]),
                "WaveTimeInSeconds": self._safe_int_convert(row[self.COL_WAVE_TIME]),
                "Infos": []
            }

    def _create_new_info(self, row: pd.Series) -> Dict[str, Any]:
        """建立新的 Info 物件"""
        return {
            "InfoID": self._safe_int_convert(row[self.COL_INFO_ID]),
            "Fishs": [],
            "TotalProbability": 0
        }

    def _update_info_properties(self, current_info: Dict[str, Any], row: pd.Series) -> None:
        """更新 Info 的屬性"""
        # 路徑 Index
        if self._is_valid_cell_value(row[self.COL_PATH_INDEX]):
            current_info["PathIndex"] = self._safe_int_convert(
                row[self.COL_PATH_INDEX])

        # 生成延遲
        if self._is_valid_cell_value(row[self.COL_START_TIME]):
            current_info["StartTimeFixedUpdateCounts"] = self._safe_int_convert(
                row[self.COL_START_TIME])

        # LifeTime
        if self._is_valid_cell_value(row[self.COL_LIFETIME]):
            current_info["LifeTimeFixedUpdateCounts"] = self._safe_int_convert(
                row[self.COL_LIFETIME])

        # SpeedCurve
        if self._is_valid_cell_value(row[self.COL_SPEED_CURVE]):
            current_info["SpeedCurve"] = self._safe_int_convert(
                row[self.COL_SPEED_CURVE])

    def _process_fish_data(self, current_info: Dict[str, Any], row: pd.Series) -> None:
        """處理魚種資料"""
        if not self._is_valid_cell_value(row[self.COL_FISH_TYPE]):
            return

        try:
            fish_type_str = str(row[self.COL_FISH_TYPE]).split()[0]
            fish_type = int(fish_type_str)
            probability = self._safe_int_convert(row[self.COL_PROBABILITY], 1)

            current_info["Fishs"].append({
                "FishType": fish_type,
                "Probability": probability
            })
            current_info["TotalProbability"] += probability

        except (ValueError, IndexError) as e:
            self.logger.warning(
                f"處理魚種資料時發生錯誤: {e}, row data: {row[self.COL_FISH_TYPE]}")

    def parse(self, df: pd.DataFrame) -> Dict[str, Any]:
        """解析 DataFrame 為結構化資料"""
        results = {}
        current_info = None
        current_wave = None

        self.logger.info("開始解析資料...")

        # 使用 itertuples 提升性能
        for row_tuple in df.itertuples(index=False, name=None):
            row = pd.Series(row_tuple)

            # 判斷是否為新 Wave 開始 (Wave_xx_xx)
            if self._is_valid_cell_value(row[self.COL_WAVE_NAME]) and str(row[self.COL_WAVE_NAME]).startswith("Wave"):
                current_wave = str(row[self.COL_WAVE_NAME])
                self._process_wave_info(row, current_wave, results)

            # 新增 InfoID
            if self._is_valid_cell_value(row[self.COL_INFO_ID], check_digit=True):
                current_info = self._create_new_info(row)
                if current_wave and current_wave in results:
                    results[current_wave]["Infos"].append(current_info)

            # 更新 Info 屬性
            if current_info:
                self._update_info_properties(current_info, row)
                self._process_fish_data(current_info, row)

        self.logger.info(f"解析完成，共處理 {len(results)} 個 Wave")
        return results

    def save_to_json(self, data: Dict[str, Any], output_path: str = None) -> str:
        """將資料儲存為 JSON 檔案"""
        if output_path is None:
            output_path = "output.json"

        # 如果檔案名沒有包含路徑，則加入輸出目錄
        if not os.path.dirname(output_path):
            output_path = os.path.join(self.output_dir, output_path)

        # 確保輸出目錄存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            self.logger.info(f"資料已儲存至: {output_path}")
            return output_path

        except Exception as e:
            self.logger.error(f"儲存 JSON 檔案失敗: {e}")
            raise

    def process(self, output_path: str = None) -> str:
        """完整的處理流程"""
        try:
            # 讀取 Excel
            df = self.read_excel()

            # 解析資料
            parsed_data = self.parse(df)

            # 儲存為 JSON
            if output_path is None:
                output_path = "Wave_Output.json"

            return self.save_to_json(parsed_data, output_path)

        except Exception as e:
            self.logger.error(f"處理過程中發生錯誤: {e}")
            raise

    def process_separate_files(self) -> list:
        """為每個 Wave 產生單獨的 JSON 檔案"""
        try:
            # 讀取 Excel
            df = self.read_excel()

            # 解析資料
            parsed_data = self.parse(df)

            output_files = []

            # 為每個 Wave 儲存單獨的 JSON 檔案
            for wave_name, wave_data in parsed_data.items():
                if not wave_data["Infos"]:
                    self.logger.warning(f"{wave_name} 中沒有任何 Info 資料")
                    continue

                output_file = f"{wave_name}.json"
                self.save_to_json(wave_data, output_file)
                output_files.append(output_file)

            return output_files

        except Exception as e:
            self.logger.error(f"處理過程中發生錯誤: {e}")
            raise


if __name__ == "__main__":
    try:
        parser = UnityJsonParser()
        # 方式2: 為每個 Wave 產生單獨的 JSON 檔案
        output_files = parser.process_separate_files()
        print(f"分別檔案處理完成！輸出檔案: {', '.join(output_files)}")

    except Exception as e:
        print(f"執行失敗: {e}")
        sys.exit(1)
