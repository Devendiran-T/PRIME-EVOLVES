import { CheckCircle2, FileText, Trash2, UploadCloud } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import type { KycDocument } from "../../services/kycService";

interface DocumentUploadFieldProps {
  label: string;
  helperText: string;
  existingDoc?: KycDocument;
  accept?: string;
  maxMb?: number;
  uploading?: boolean;
  progress?: number;
  disabled?: boolean;
  onSelectFile: (file: File) => void;
  onRemove?: (documentId: number) => void;
}

const ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png", "application/pdf"];

export function DocumentUploadField({
  label,
  helperText,
  existingDoc,
  accept = ".jpg,.jpeg,.png,.pdf",
  maxMb = 10,
  uploading = false,
  progress = 0,
  disabled = false,
  onSelectFile,
  onRemove,
}: DocumentUploadFieldProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  const handleFile = (file: File | undefined) => {
    if (!file) return;
    setLocalError(null);
    if (!ALLOWED_TYPES.includes(file.type)) {
      setLocalError("Unsupported format. Allowed: JPG, JPEG, PNG, PDF.");
      return;
    }
    if (file.size > maxMb * 1024 * 1024) {
      setLocalError(`File exceeds maximum size of ${maxMb} MB.`);
      return;
    }
    if (file.type.startsWith("image/") && typeof URL.createObjectURL === "function") {
      setPreviewUrl(URL.createObjectURL(file));
    } else {
      setPreviewUrl(null);
    }
    onSelectFile(file);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    if (disabled || uploading) return;
    handleFile(e.dataTransfer.files?.[0]);
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold text-white">{label}</span>
        {existingDoc && (
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#20C997]">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Uploaded
          </span>
        )}
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled && !uploading) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`rounded-xl border border-dashed p-4 transition-colors ${
          dragging
            ? "border-gold bg-gold/10"
            : existingDoc
            ? "border-[#20C997]/40 bg-obsidianPanel"
            : "border-borderSubtle bg-obsidianPanel hover:border-gold/40"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          aria-label={label}
          accept={accept}
          disabled={disabled || uploading}
          onChange={(e) => handleFile(e.target.files?.[0])}
          className="hidden"
        />

        {existingDoc ? (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              {previewUrl ? (
                <img
                  src={previewUrl}
                  alt={existingDoc.original_filename}
                  className="h-12 w-12 rounded-lg border border-borderSubtle object-cover"
                />
              ) : (
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg border border-gold/25 bg-gold/10 text-gold">
                  <FileText className="h-5 w-5" />
                </div>
              )}
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold text-white">
                  {existingDoc.original_filename}
                </p>
                <p className="text-[11px] text-textSecondary">
                  {(existingDoc.file_size / 1024).toFixed(1)} KB · {existingDoc.mime_type}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={disabled || uploading}
                onClick={() => inputRef.current?.click()}
                className="rounded-lg border border-borderSubtle px-2.5 py-1.5 text-[11px] font-medium text-white hover:border-gold/40 disabled:opacity-50"
              >
                Replace
              </button>
              {onRemove && (
                <button
                  type="button"
                  disabled={disabled || uploading}
                  aria-label={`Remove ${label}`}
                  onClick={() => {
                    setPreviewUrl(null);
                    onRemove(existingDoc.id);
                  }}
                  className="rounded-lg border border-[#F05D5E]/35 p-1.5 text-[#F05D5E] hover:bg-[#F05D5E]/10 disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center py-3 text-center">
            <UploadCloud className="h-7 w-7 text-gold" />
            <p className="mt-2 text-xs font-medium text-white">
              Drag & drop file here, or{" "}
              <button
                type="button"
                disabled={disabled || uploading}
                onClick={() => inputRef.current?.click()}
                className="font-semibold text-champagne underline hover:text-gold"
              >
                browse files
              </button>
            </p>
            <p className="mt-1 text-[11px] text-textSecondary">{helperText}</p>
          </div>
        )}

        {uploading && (
          <div className="mt-3 space-y-1">
            <div className="flex justify-between text-[10px] text-champagne">
              <span>Encrypting & uploading...</span>
              <span>{progress}%</span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-obsidian">
              <div
                className="h-full bg-gold transition-all duration-150"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {localError && <p className="text-xs text-[#F05D5E]">{localError}</p>}
    </div>
  );
}
