import {registerRoot, Composition} from 'remotion';
import {Video, TOTAL} from './Video';
import {LitRoad} from './LitRoad';
import {Scene3D} from './Scene3D';
import {Still3D} from './Still3D';
import {PoleModel, poleMeta} from './PoleModel';
import {InfoReel} from './Info';
import {TrailerCut, FPS as TFPS, TRAILER_LEN} from './TrailerCut';
const Root = () => (<>
  <Composition id="Boom" component={Video} durationInFrames={TOTAL} fps={30} width={1920} height={1080} />
  <Composition id="LitRoad" component={LitRoad} durationInFrames={361} fps={30} width={1920} height={1080} defaultProps={{bg: null}} />
  <Composition id="Scene3D" component={Scene3D} durationInFrames={361} fps={30} width={1920} height={1080} />
  <Composition id="Gorge3D" component={Scene3D} durationInFrames={451} fps={30} width={1920} height={1080} defaultProps={{shot: 'gorge-high'}} />
  <Composition id="Still3D" component={Still3D} durationInFrames={1} fps={30} width={1920} height={1080} />
  <Composition id="Move3D" component={Still3D} durationInFrames={180} fps={30} width={1920} height={1080} />
  <Composition id="Trailer" component={TrailerCut} durationInFrames={TRAILER_LEN*30} fps={30} width={1920} height={1080} />
  <Composition id="InfoReel" component={InfoReel} durationInFrames={360} fps={30} width={1920} height={1080} />
  <Composition id="PoleModel" component={PoleModel} calculateMetadata={poleMeta} defaultProps={{shot: 'hero'}} durationInFrames={90} fps={30} width={1920} height={1080} />
</>);
registerRoot(Root);
