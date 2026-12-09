export type ExerciseType =
  | 'multiple-choice'
  | 'true-false'
  | 'image-selection'
  | 'matching'
  | 'drag-and-drop'
  | 'fill-answer'
  | 'sequence-order'
  | 'scenario';

export type ExerciseAnswer = string | string[];

export interface ExerciseQuestion {
  id: string;
  type: ExerciseType;
  title: string;
  instruction?: string;
  options?: string[];
  optionIds?: string[];
  imageOptions?: { id: string; label: string; emoji: string }[];
  pairs?: { left: string; right: string }[];
  matchItems?: { leftItems: { id: string; text: string }[]; rightItems: { id: string; text: string }[] };
  items?: string[];
  itemIds?: string[];
  backendBoolean?: boolean;
  answer: ExerciseAnswer;
  explanation?: string;
  scenario?: string;
}

export interface ExerciseComponentProps {
  question: ExerciseQuestion;
  value: ExerciseAnswer | undefined;
  onChange: (answer: ExerciseAnswer) => void;
  disabled?: boolean;
}
