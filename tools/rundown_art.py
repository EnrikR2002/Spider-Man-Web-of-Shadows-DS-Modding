"""Private connected Rundown chase poses for the native 2099 player rig."""
from tools.kit_choreography import Clip, author

# The start finishes where the loop begins, and the impact begins from the
# loop's leading shoulder. The body leans ahead while the limbs counter-swing.
START = Clip('rundown_start', 7, {
    'root': [(0,(0.,3.6,0.)),(3,(0.,3.3,.18)),(6,(0.,3.35,.38))],
    'pitch': [(0,12.),(3,27.),(6,35.)], 'yaw': [(0,-6.),(3,-17.),(6,-24.)],
    'spine_pitch': [(0,5.),(6,9.)], 'spine_twist': [(0,-5.),(6,-20.)],
    'head_pitch': [(0,-8.),(6,-28.)],
    'hand_l': [(0,(1.5,-.3,1.2)),(3,(1.6,.1,2.2)),(6,(1.3,.6,2.8))],
    'hand_r': [(0,(-1.5,-.3,.7)),(3,(-2.,-.6,-.2)),(6,(-2.25,-.5,-1.))],
    'foot_l': [(0,(1.,-3.,1.)),(3,(1.,-2.8,1.5)),(6,(1.,-2.3,2.))],
    'foot_r': [(0,(-1.,-3.,-1.)),(3,(-1.,-3.4,-1.4)),(6,(-1.,-3.3,-1.8))],
})
RUN = Clip('rundown_chase', 16, {
    'root': [(0,(0.,3.35,.38)),(4,(0.,3.55,.35)),(8,(0.,3.3,.38)),(12,(0.,3.55,.35)),(15,(0.,3.35,.38))],
    'pitch': [(0,35.),(7,30.),(15,35.)], 'yaw': [(0,-24.),(4,0.),(8,24.),(12,0.),(15,-24.)],
    'spine_pitch': [(0,9.),(8,8.),(15,9.)], 'spine_twist': [(0,-20.),(8,20.),(15,-20.)],
    'head_pitch': [(0,-28.),(15,-28.)],
    'hand_l': [(0,(1.3,.6,2.8)),(4,(1.9,.0,1.)),(8,(2.25,-.5,-1.)),(12,(1.9,0.,1.)),(15,(1.3,.6,2.8))],
    'hand_r': [(0,(-2.25,-.5,-1.)),(4,(-1.9,0.,1.)),(8,(-1.3,.6,2.8)),(12,(-1.9,0.,1.)),(15,(-2.25,-.5,-1.))],
    'foot_l': [(0,(1.,-2.3,2.)),(4,(1.,-3.4,0.)),(8,(1.,-3.3,-1.8)),(12,(1.,-2.5,-.2)),(15,(1.,-2.3,2.))],
    'foot_r': [(0,(-1.,-3.3,-1.8)),(4,(-1.,-2.5,-.2)),(8,(-1.,-2.3,2.)),(12,(-1.,-3.4,0.)),(15,(-1.,-3.3,-1.8))],
})
IMPACT = Clip('rundown_shoulder', 12, {
    'root': [(0,(0.,3.35,.38)),(3,(0.,3.05,.48)),(6,(0.,3.15,.2)),(11,(0.,3.5,-.1))],
    'pitch': [(0,35.),(3,45.),(6,25.),(11,8.)],
    'yaw': [(0,-24.),(3,-38.),(6,-20.),(11,-5.)],
    'spine_pitch': [(0,9.),(3,18.),(6,8.),(11,0.)],
    'spine_twist': [(0,-20.),(3,-30.),(8,-10.),(11,0.)],
    'head_pitch': [(0,-28.),(3,-36.),(11,-6.)],
    'hand_l': [(0,(1.3,.6,2.8)),(3,(1.15,.6,2.4)),(7,(1.5,.0,1.8)),(11,(1.5,-.4,1.))],
    'hand_r': [(0,(-2.25,-.5,-1.)),(3,(-2.2,-.4,-1.2)),(7,(-1.8,-.2,.3)),(11,(-1.5,-.4,.8))],
    'foot_l': [(0,(1.,-2.3,2.)),(3,(1.05,-2.8,2.1)),(7,(1.,-3.1,1.4)),(11,(1.,-3.,1.))],
    'foot_r': [(0,(-1.,-3.3,-1.8)),(3,(-1.05,-3.4,-1.7)),(7,(-1.,-3.3,-1.2)),(11,(-1.,-3.,-1.))],
})
CLIPS = (START, RUN, IMPACT)
NAMES = ('zz_RD_Start.sca', 'zz_RD_Run.sca', 'zz_RD_Impact.sca')
TEMPLATES = ('spd_DashStart.sca', 'spd_Dash.sca', 'spd_DashSlamAttack.sca')


def resources(names, blobs, parents):
    """Author SCA only; native action timing, contacts, audio and XBD stay intact."""
    idle = blobs[names.index('spd_Idle.sca')]
    return {name: author(blobs[names.index(template)], idle, parents, clip)[0]
            for name, template, clip in zip(NAMES, TEMPLATES, CLIPS)}
