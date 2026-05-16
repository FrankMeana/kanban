import { useState } from "react";
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import clsx from "clsx";
import type { Card } from "@/lib/kanban";

type KanbanCardProps = {
  card: Card;
  onRenameTitle: (cardId: string, title: string) => void;
  onRenameDetails: (cardId: string, details: string) => void;
  onDelete: (cardId: string) => void;
};

export const KanbanCard = ({
  card,
  onRenameTitle,
  onRenameDetails,
  onDelete,
}: KanbanCardProps) => {
  const [editingField, setEditingField] = useState<"title" | "details" | null>(null);
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: card.id, disabled: editingField !== null });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <article
      ref={setNodeRef}
      style={style}
      className={clsx(
        "flex flex-col gap-4 rounded-2xl border border-transparent bg-white px-4 py-4 shadow-[0_12px_24px_rgba(3,33,71,0.08)]",
        "transition-all duration-150",
        editingField !== null && "ring-2 ring-[rgba(32,157,215,0.22)]",
        isDragging && "opacity-60 shadow-[0_18px_32px_rgba(3,33,71,0.16)]"
      )}
      {...(editingField === null ? attributes : {})}
      {...(editingField === null ? listeners : {})}
      data-testid={`card-${card.id}`}
    >
      <div className="min-w-0">
        {editingField === "title" ? (
          <input
            value={card.title}
            onChange={(event) => onRenameTitle(card.id, event.target.value)}
            onBlur={() => setEditingField(null)}
            onKeyDown={(event) => {
              if (event.key === "Escape" || event.key === "Enter") {
                event.currentTarget.blur();
              }
            }}
            className="w-full bg-transparent font-display text-base leading-7 font-semibold text-[var(--navy-dark)] outline-none"
            aria-label="Card title"
            autoFocus
          />
        ) : (
          <button
            type="button"
            onClick={() => setEditingField("title")}
            className="block w-full break-words text-left font-display text-base leading-8 font-semibold text-[var(--navy-dark)]"
          >
            {card.title}
          </button>
        )}

        {editingField === "details" ? (
          <textarea
            value={card.details}
            onChange={(event) => onRenameDetails(card.id, event.target.value)}
            onBlur={() => setEditingField(null)}
            onKeyDown={(event) => {
              if (event.key === "Escape") {
                event.currentTarget.blur();
              }
            }}
            rows={3}
            className="mt-2 w-full resize-none bg-transparent text-sm leading-7 text-[var(--gray-text)] outline-none"
            aria-label="Card details"
            autoFocus
          />
        ) : (
          <button
            type="button"
            onClick={() => setEditingField("details")}
            className="mt-2 block w-full break-words text-left text-sm leading-7 text-[var(--gray-text)]"
          >
            {card.details}
          </button>
        )}
      </div>
      <div className="flex justify-end border-t border-[var(--stroke)] pt-3">
        <button
          type="button"
          onPointerDown={(event) => event.stopPropagation()}
          onClick={(event) => {
            event.stopPropagation();
            const confirmed = window.confirm(
              `Delete "${card.title}"? This cannot be undone.`
            );
            if (confirmed) {
              onDelete(card.id);
            }
          }}
          className="rounded-full border border-transparent p-2 text-[var(--gray-text)] transition hover:border-[var(--stroke)] hover:text-[var(--secondary-purple)]"
          aria-label={`Delete ${card.title}`}
        >
          <svg
            aria-hidden="true"
            viewBox="0 0 24 24"
            className="h-4 w-4"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M3 6h18" />
            <path d="M8 6V4h8v2" />
            <path d="M6 6l1 14h10l1-14" />
            <path d="M10 11v6" />
            <path d="M14 11v6" />
          </svg>
        </button>
      </div>
    </article>
  );
};
