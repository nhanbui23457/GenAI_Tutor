import MultipleChoice from './MultipleChoice';
import TrueFalse from './TrueFalse';
import ImageSelection from './ImageSelection';
import Matching from './Matching';
import DragAndDrop from './DragAndDrop';
import FillAnswer from './FillAnswer';
import SequenceOrder from './SequenceOrder';
import ScenarioQuestion from './ScenarioQuestion';
import type { ExerciseComponentProps } from './types';

export default function ExerciseQuestionRenderer(props: ExerciseComponentProps) {
  switch (props.question.type) {
    case 'multiple-choice': return <MultipleChoice {...props} />;
    case 'true-false': return <TrueFalse {...props} />;
    case 'image-selection': return <ImageSelection {...props} />;
    case 'matching': return <Matching {...props} />;
    case 'drag-and-drop': return <DragAndDrop {...props} />;
    case 'fill-answer': return <FillAnswer {...props} />;
    case 'sequence-order': return <SequenceOrder {...props} />;
    case 'scenario': return <ScenarioQuestion {...props} />;
    default: return <p className="rounded-xl bg-amber-50 p-4 text-amber-800">Dạng câu hỏi này chưa được hỗ trợ.</p>;
  }
}
