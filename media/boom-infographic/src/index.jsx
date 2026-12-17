import {registerRoot, Composition} from 'remotion';
import {Video, TOTAL} from './Video';
import {LitRoad} from './LitRoad';
const Root = () => (<>
  <Composition id="Boom" component={Video} durationInFrames={TOTAL} fps={30} width={1920} height={1080} />
  <Composition id="LitRoad" component={LitRoad} durationInFrames={361} fps={30} width={1920} height={1080} defaultProps={{bg: null}} />
</>);
registerRoot(Root);
