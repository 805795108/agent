"use client";

import { CheckCircle2, Circle, XCircle } from "lucide-react";
import { useCallback, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import { DataProcessStep } from "./steps/DataProcessStep";
import { FileCustomTextStep } from "./steps/FileCustomTextStep";
import { FileLinkStep } from "./steps/FileLinkStep";
import { FileLocalStep } from "./steps/FileLocalStep";
import { PreviewDataStep } from "./steps/PreviewDataStep";
import { UploadConfirmStep } from "./steps/UploadConfirmStep";
import type { ImportChunkSettings, ImportSource, ImportSourceItem } from "./types";
import { DEFAULT_CHUNK_SETTINGS, STEP_CONFIGS } from "./types";

interface ImportWizardProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  source: ImportSource;
  kbId: string;
}

export function ImportWizard({ open, onOpenChange, source, kbId }: ImportWizardProps) {
  const steps = STEP_CONFIGS[source];
  const [activeStep, setActiveStep] = useState(0);
  const [items, setItems] = useState<ImportSourceItem[]>([]);
  const [chunkSettings, setChunkSettings] = useState<ImportChunkSettings>(DEFAULT_CHUNK_SETTINGS);

  const reset = useCallback(() => {
    setActiveStep(0);
    setItems([]);
    setChunkSettings(DEFAULT_CHUNK_SETTINGS);
  }, []);

  const handleOpenChange = useCallback(
    (nextOpen: boolean) => {
      if (!nextOpen) reset();
      onOpenChange(nextOpen);
    },
    [onOpenChange, reset],
  );

  const canNext = (() => {
    if (activeStep === 0) {
      if (source === "fileLocal") return items.some((i) => i.dbFileId);
      if (source === "fileLink") return items.some((i) => i.link);
      if (source === "fileCustom") return items.some((i) => i.rawText?.trim());
    }
    return true;
  })();

  const goNext = () => setActiveStep((s) => Math.min(s + 1, steps.length - 1));
  const goPrev = () => setActiveStep((s) => Math.max(s - 1, 0));

  const renderStep = () => {
    // Step 0: source-specific
    if (activeStep === 0) {
      switch (source) {
        case "fileLocal":
          return <FileLocalStep kbId={kbId} items={items} setItems={setItems} />;
        case "fileLink":
          return <FileLinkStep items={items} setItems={setItems} />;
        case "fileCustom":
          return <FileCustomTextStep items={items} setItems={setItems} />;
      }
    }
    // Step 1: data process
    if (activeStep === 1) {
      return <DataProcessStep settings={chunkSettings} setSettings={setChunkSettings} />;
    }
    // Step 2: preview
    if (activeStep === 2) {
      return (
        <PreviewDataStep
          kbId={kbId}
          items={items}
          source={source}
          chunkSettings={chunkSettings}
        />
      );
    }
    // Step 3: confirm & upload
    if (activeStep === 3) {
      return (
        <UploadConfirmStep
          kbId={kbId}
          items={items}
          setItems={setItems}
          source={source}
          chunkSettings={chunkSettings}
          onComplete={() => {
            setTimeout(() => handleOpenChange(false), 1500);
          }}
        />
      );
    }
    return null;
  };

  const isLastStep = activeStep === steps.length - 1;
  const allDone = isLastStep && items.length > 0 && items.every((i) => i.status === "finish");

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>导入数据</DialogTitle>
        </DialogHeader>

        {/* Stepper */}
        <div className="flex items-center gap-1 py-2">
          {steps.map((step, idx) => {
            const isDone = idx < activeStep;
            const isCurrent = idx === activeStep;
            const hasError = isLastStep && items.some((i) => i.status === "error");
            return (
              <div key={idx} className="flex items-center gap-1">
                {idx > 0 && (
                  <div
                    className={`h-px w-6 ${isDone ? "bg-primary" : "bg-border"}`}
                  />
                )}
                <div className="flex items-center gap-1.5">
                  {hasError && isCurrent ? (
                    <XCircle className="size-4 text-destructive" />
                  ) : isDone ? (
                    <CheckCircle2 className="size-4 text-primary" />
                  ) : isCurrent ? (
                    <Circle className="size-4 text-primary" />
                  ) : (
                    <Circle className="size-4 text-muted-foreground/40" />
                  )}
                  <span
                    className={`text-xs ${
                      isCurrent
                        ? "font-medium text-foreground"
                        : isDone
                          ? "text-primary"
                          : "text-muted-foreground"
                    }`}
                  >
                    {step.title}
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {/* Step Content */}
        <div className="min-h-[300px]">{renderStep()}</div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-border pt-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleOpenChange(false)}
          >
            {allDone ? "关闭" : "取消"}
          </Button>
          <div className="flex gap-2">
            {activeStep > 0 && !isLastStep && (
              <Button variant="outline" size="sm" onClick={goPrev}>
                上一步
              </Button>
            )}
            {!isLastStep && (
              <Button size="sm" onClick={goNext} disabled={!canNext}>
                下一步
              </Button>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
