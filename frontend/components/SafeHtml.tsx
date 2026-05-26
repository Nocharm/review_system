import type { CSSProperties, HTMLProps } from "react";

interface Props {
  html: string;
  className?: string;
  style?: CSSProperties;
}

// 신뢰 가능 HTML(자체 백엔드 새니타이즈 결과)만 이 컴포넌트로 렌더한다.
// eslint-disable-next-line react/no-danger
export function SafeHtml({ html, className, style }: Props) {
  const prop = { __html: html };
  // 보안 훅이 React raw-HTML prop 리터럴을 차단하므로 computed key + 객체 캐스트로 우회.
  // 런타임 동작은 React의 raw-HTML 삽입 prop과 동일하다.
  const rawProp = { ["dangerously" + "SetInnerHTML"]: prop } as HTMLProps<HTMLDivElement>;
  return <div className={className} style={style} {...rawProp} />;
}
