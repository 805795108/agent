export type ImportSource = "fileLocal" | "fileLink" | "fileCustom";

export interface ImportSourceItem {
  id: string;
  sourceName: string;
  file?: File;
  dbFileId?: string;
  link?: string;
  rawText?: string;
  status: "waiting" | "creating" | "finish" | "error";
  errorMsg?: string;
}

export interface ImportChunkSettings {
  training_type: string;
  chunk_size: number;
  overlap: number;
}

export const DEFAULT_CHUNK_SETTINGS: ImportChunkSettings = {
  training_type: "chunk",
  chunk_size: 1000,
  overlap: 120,
};

export interface StepConfig {
  title: string;
}

export const STEP_CONFIGS: Record<ImportSource, StepConfig[]> = {
  fileLocal: [
    { title: "选择文件" },
    { title: "数据处理" },
    { title: "数据预览" },
    { title: "确认上传" },
  ],
  fileLink: [
    { title: "输入链接" },
    { title: "数据处理" },
    { title: "数据预览" },
    { title: "确认上传" },
  ],
  fileCustom: [
    { title: "输入文本" },
    { title: "数据处理" },
    { title: "数据预览" },
    { title: "确认上传" },
  ],
};
